/*
 * MultiSpeaker — PipeWire Engine
 *
 * This is the first real audio engine for MultiSpeaker.
 *
 * IMPORTANT:
 *
 * MultiSpeaker does NOT process PCM audio itself.
 *
 * Instead, we ask PipeWire to create a virtual sink using its
 * native combine-stream module:
 *
 *              Applications
 *                   │
 *                   ▼
 *             ┌─────────────┐
 *             │ MultiSpeaker│
 *             │ virtual sink│
 *             └──────┬──────┘
 *                    │
 *          ┌─────────┼─────────┐
 *          ▼         ▼         ▼
 *       Speaker     HDMI     Bluetooth
 *
 * PipeWire owns the actual audio graph and realtime processing.
 */


/*
 * GNU/POSIX interfaces are used here because this is a Linux
 * PipeWire backend.
 */
#define _GNU_SOURCE

#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

#include <pipewire/pipewire.h>
#include <pipewire/impl-module.h>


#define MULTISPEAKER_NODE_NAME \
    "amartya_multispeaker"

#define MULTISPEAKER_DESCRIPTION \
    "MultiSpeaker"


/*
 * The event loop is used only to keep the engine alive and to
 * allow PipeWire to manage the loaded module while the beta
 * engine is running.
 */
static struct pw_main_loop *main_loop = NULL;


/*
 * Loaded combine-stream module.
 *
 * The module itself lives in PipeWire's graph. We only retain
 * the handle so that we can cleanly destroy it when MultiSpeaker
 * exits.
 */
static struct pw_impl_module *combine_module = NULL;


/*
 * Signal handler.
 *
 * We do not destroy PipeWire objects directly from a signal
 * handler. We simply ask the main loop to stop and perform
 * cleanup normally afterwards.
 */
static void
handle_signal(int signal_number)
{
    (void)signal_number;

    if (main_loop != NULL)
        pw_main_loop_quit(main_loop);
}


/*
 * Which outputs does MultiSpeaker route to?
 *
 * The GUI writes the user's choice to:
 *
 *     $XDG_CONFIG_HOME/amartya-multispeaker/outputs.conf
 *     (default: ~/.config/amartya-multispeaker/outputs.conf)
 *
 * One PipeWire node name per line. Lines starting with '#' and
 * blank lines are ignored.
 *
 *   - file missing      -> route to ALL Audio/Sink outputs
 *   - file present      -> route ONLY to the outputs listed
 *                          (an empty file means no outputs)
 */
#define MAX_OUTPUTS 64

static int routed_output_count = -1;   /* -1 = all outputs */


/*
 * Names are inserted into a PipeWire argument string, so anything
 * that could change its meaning is rejected: quotes, backslashes,
 * control characters, wildcard/regex characters, and the leading
 * '!' or '~' that PipeWire treats as negation / regex.
 */
static int
valid_output_name(const char *name)
{
    if (name[0] == '\0' || name[0] == '!' || name[0] == '~')
        return 0;

    for (const char *c = name; *c != '\0'; c++) {
        unsigned char u = (unsigned char)*c;

        if (u < 0x20 || u == 0x7f)
            return 0;

        if (*c == '"' || *c == '\\' || *c == '*' ||
            *c == '?' || *c == '[')
            return 0;
    }

    return 1;
}


static char *
config_file_path(void)
{
    const char *xdg = getenv("XDG_CONFIG_HOME");
    const char *home = getenv("HOME");
    char *path = NULL;

    if (xdg != NULL && xdg[0] == '/') {
        if (asprintf(&path,
                     "%s/amartya-multispeaker/outputs.conf",
                     xdg) < 0)
            return NULL;
    } else if (home != NULL && home[0] != '\0') {
        if (asprintf(&path,
                     "%s/.config/amartya-multispeaker/outputs.conf",
                     home) < 0)
            return NULL;
    }

    return path;
}


/*
 * Returns 1 and fills `names` if the config file exists,
 * 0 if there is no (readable) config file.
 */
static int
load_outputs(char *names[MAX_OUTPUTS], int *count)
{
    char *path = config_file_path();
    FILE *file;
    char line[1024];

    *count = 0;

    if (path == NULL)
        return 0;

    file = fopen(path, "r");

    if (file == NULL) {
        if (errno != ENOENT)
            fprintf(
                stderr,
                "MultiSpeaker: cannot read %s: %s "
                "(routing to all outputs)\n",
                path,
                strerror(errno)
            );

        free(path);
        return 0;
    }

    while (fgets(line, sizeof line, file) != NULL) {
        char *start = line;
        size_t len;

        while (*start != '\0' && isspace((unsigned char)*start))
            start++;

        len = strlen(start);

        while (len > 0 && isspace((unsigned char)start[len - 1]))
            start[--len] = '\0';

        if (len == 0 || start[0] == '#')
            continue;

        if (!valid_output_name(start)) {
            fprintf(
                stderr,
                "MultiSpeaker: ignoring invalid output name: %s\n",
                start
            );
            continue;
        }

        if (*count >= MAX_OUTPUTS) {
            fprintf(
                stderr,
                "MultiSpeaker: too many outputs, ignoring: %s\n",
                start
            );
            continue;
        }

        names[*count] = strdup(start);

        if (names[*count] != NULL)
            (*count)++;
    }

    fclose(file);
    free(path);

    return 1;
}


/*
 * Build the arguments passed to PipeWire's combine-stream module.
 *
 * `combine.latency-compensate = false` is intentional for the
 * first beta: we want the lowest practical added latency.
 *
 * With no config file the module follows every Audio/Sink except
 * itself (the explicit node.name exclusion prevents MultiSpeaker
 * from routing audio back into itself). With a config file it
 * follows only the listed outputs.
 *
 * The returned string is allocated and must be freed.
 */
static char *
build_combine_args(void)
{
    char *names[MAX_OUTPUTS];
    int count = 0;
    int have_config = load_outputs(names, &count);

    char *buffer = NULL;
    size_t size = 0;
    FILE *out = open_memstream(&buffer, &size);

    if (out == NULL) {
        for (int i = 0; i < count; i++)
            free(names[i]);
        return NULL;
    }

    fputs(
        "combine.mode = sink "
        "node.name = \"" MULTISPEAKER_NODE_NAME "\" "
        "node.description = \"" MULTISPEAKER_DESCRIPTION "\" "
        "combine.latency-compensate = false "
        "combine.props = { "
            "audio.position = [ FL FR ] "
            "node.virtual = true "
        "} "
        "stream.props = { "
            "stream.dont-remix = true "
        "} "
        "stream.rules = [ ",
        out
    );

    if (!have_config) {
        routed_output_count = -1;

        fputs(
            "{ matches = [ { "
                "media.class = \"Audio/Sink\" "
                "node.name = \"!" MULTISPEAKER_NODE_NAME "\" "
            "} ] "
            "actions = { create-stream = { } } } ",
            out
        );
    } else {
        routed_output_count = count;

        if (count > 0) {
            fputs("{ matches = [ ", out);

            for (int i = 0; i < count; i++)
                fprintf(
                    out,
                    "{ media.class = \"Audio/Sink\" "
                    "node.name = \"%s\" } ",
                    names[i]
                );

            fputs(
                "] actions = { create-stream = { } } } ",
                out
            );
        }
    }

    fputs("]", out);
    fclose(out);

    for (int i = 0; i < count; i++)
        free(names[i]);

    return buffer;
}


/*
 * Start the MultiSpeaker PipeWire engine.
 */
static int
start_engine(void)
{
    struct pw_context *context;


    /*
     * Create a PipeWire main loop.
     */
    main_loop = pw_main_loop_new(NULL);

    if (main_loop == NULL) {
        fprintf(
            stderr,
            "MultiSpeaker: failed to create PipeWire main loop\n"
        );

        return -1;
    }


    /*
     * Create a PipeWire context attached to our loop.
     */
    context = pw_context_new(
        pw_main_loop_get_loop(main_loop),
        NULL,
        0
    );

    if (context == NULL) {
        fprintf(
            stderr,
            "MultiSpeaker: failed to create PipeWire context\n"
        );

        return -1;
    }


    /*
     * Connect to the user's PipeWire daemon.
     */
    struct pw_core *core = pw_context_connect(
        context,
        NULL,
        0
    );

    if (core == NULL) {
        fprintf(
            stderr,
            "MultiSpeaker: failed to connect to PipeWire: %s\n",
            strerror(errno)
        );

        pw_context_destroy(context);
        return -1;
    }


    /*
     * Load PipeWire's native combine-stream module.
     *
     * This is the important step:
     *
     * We are asking PipeWire itself to create and manage the
     * realtime audio graph.
     */
    char *combine_args = build_combine_args();

    if (combine_args == NULL) {
        fprintf(
            stderr,
            "MultiSpeaker: failed to build module arguments\n"
        );

        pw_core_disconnect(core);
        pw_context_destroy(context);

        return -1;
    }

    combine_module = pw_context_load_module(
        context,
        "libpipewire-module-combine-stream",
        combine_args,
        NULL
    );

    free(combine_args);

    if (combine_module == NULL) {
        fprintf(
            stderr,
            "MultiSpeaker: failed to load "
            "libpipewire-module-combine-stream\n"
        );

        pw_core_disconnect(core);
        pw_context_destroy(context);

        return -1;
    }


    printf(
        "MultiSpeaker engine started.\n"
    );

    printf(
        "Virtual sink: %s\n",
        MULTISPEAKER_DESCRIPTION
    );

    if (routed_output_count < 0)
        printf(
            "Routing mode: all Audio/Sink outputs\n"
        );
    else
        printf(
            "Routing mode: %d selected output(s)\n",
            routed_output_count
        );

    printf(
        "Latency compensation: disabled\n"
    );

    printf(
        "Listening for PipeWire graph changes...\n"
    );

    fflush(stdout);


    /*
     * PipeWire now owns the actual audio graph.
     *
     * The combine-stream module watches matching sinks and
     * creates/removes its internal streams as the graph changes.
     */
    pw_main_loop_run(main_loop);


    /*
     * IMPORTANT:
     *
     * Destroy the combine module before disconnecting from
     * PipeWire so the virtual sink disappears cleanly.
     */
    if (combine_module != NULL) {
        pw_impl_module_destroy(combine_module);
        combine_module = NULL;
    }


    pw_core_disconnect(core);
    pw_context_destroy(context);

    pw_main_loop_destroy(main_loop);
    main_loop = NULL;


    printf(
        "MultiSpeaker engine stopped.\n"
    );

    return 0;
}


int
main(int argc, char **argv)
{
    (void)argc;
    (void)argv;


    /*
     * Initialize the PipeWire library.
     */
    pw_init(&argc, &argv);


    /*
     * Ctrl+C / termination handling.
     */
    signal(SIGINT, handle_signal);
    signal(SIGTERM, handle_signal);


    int result = start_engine();


    /*
     * Release PipeWire library resources.
     */
    pw_deinit();


    return result == 0 ? EXIT_SUCCESS : EXIT_FAILURE;
}
