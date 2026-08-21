/*
 * MultiSpeaker — PipeWire Graph Observer
 *
 * This is deliberately a very small first step.
 *
 * It does NOT:
 *   - create audio nodes
 *   - create links
 *   - process audio
 *   - modify the PipeWire graph
 *
 * It only connects to PipeWire and observes the registry.
 *
 * The registry is the foundation of elastic device discovery:
 *
 *   device appears
 *        ↓
 *   registry event
 *        ↓
 *   MultiSpeaker learns about it
 *
 *   device disappears
 *        ↓
 *   registry removal event
 *        ↓
 *   MultiSpeaker updates its state
 */

#include <stdio.h>
#include <stdint.h>

#include <pipewire/pipewire.h>
#include <spa/utils/dict.h>


/*
 * Called whenever PipeWire exposes a new global object.
 *
 * At this stage we simply print the object information.
 * Later this callback will become our device-discovery layer.
 */
static void
registry_global(
        void *data,
        uint32_t id,
        uint32_t permissions,
        const char *type,
        uint32_t version,
        const struct spa_dict *props)
{
    const char *media_class = NULL;
    const char *node_name = NULL;
    const char *node_description = NULL;

    if (props != NULL) {
        media_class = spa_dict_lookup(props, PW_KEY_MEDIA_CLASS);
        node_name = spa_dict_lookup(props, PW_KEY_NODE_NAME);
        node_description = spa_dict_lookup(
            props,
            PW_KEY_NODE_DESCRIPTION
        );
    }

    /*
     * For now print every object.
     *
     * We will later filter this to the objects relevant to
     * MultiSpeaker: audio sinks, nodes, ports and links.
     */
    printf(
        "GLOBAL id=%u type=%s",
        id,
        type != NULL ? type : "(unknown)"
    );

    if (media_class != NULL)
        printf(" media.class=%s", media_class);

    if (node_name != NULL)
        printf(" node.name=%s", node_name);

    if (node_description != NULL)
        printf(" description=%s", node_description);

    printf("\n");

    fflush(stdout);
}


/*
 * Called when an object disappears from the PipeWire registry.
 *
 * This is the event that will eventually allow MultiSpeaker to
 * react immediately when a speaker/headphone/USB device is removed.
 */
static void
registry_global_remove(
        void *data,
        uint32_t id)
{
    printf(
        "GLOBAL_REMOVE id=%u\n",
        id
    );

    fflush(stdout);
}


int
main(int argc, char *argv[])
{
    struct pw_main_loop *loop;
    struct pw_context *context;
    struct pw_core *core;
    struct pw_registry *registry;

    struct spa_hook registry_listener;


    /*
     * Initialize PipeWire's global library state.
     */
    pw_init(&argc, &argv);


    /*
     * Create an event loop.
     *
     * This is important for our design:
     *
     * MultiSpeaker should react to PipeWire events rather than
     * continuously polling the system.
     */
    loop = pw_main_loop_new(NULL);

    if (loop == NULL) {
        fprintf(stderr, "Failed to create PipeWire main loop\n");
        return 1;
    }


    /*
     * Create a PipeWire client context.
     */
    context = pw_context_new(
        pw_main_loop_get_loop(loop),
        NULL,
        0
    );

    if (context == NULL) {
        fprintf(stderr, "Failed to create PipeWire context\n");
        pw_main_loop_destroy(loop);
        return 1;
    }


    /*
     * Connect to the user's running PipeWire instance.
     */
    core = pw_context_connect(
        context,
        NULL,
        0
    );

    if (core == NULL) {
        fprintf(stderr, "Failed to connect to PipeWire\n");

        pw_context_destroy(context);
        pw_main_loop_destroy(loop);

        return 1;
    }


    /*
     * Obtain the PipeWire registry.
     *
     * The registry is the part we're particularly interested in.
     * It lets us observe objects appearing and disappearing from
     * the graph.
     */
    registry = pw_core_get_registry(
        core,
        PW_VERSION_REGISTRY,
        0
    );

    if (registry == NULL) {
        fprintf(stderr, "Failed to obtain PipeWire registry\n");

        pw_core_disconnect(core);
        pw_context_destroy(context);
        pw_main_loop_destroy(loop);

        return 1;
    }


    /*
     * Subscribe to registry events.
     */
    static const struct pw_registry_events registry_events = {
        PW_VERSION_REGISTRY_EVENTS,
        .global = registry_global,
        .global_remove = registry_global_remove,
    };

    pw_registry_add_listener(
        registry,
        &registry_listener,
        &registry_events,
        NULL
    );


    printf("MultiSpeaker PipeWire observer started.\n");
    printf("Listening for PipeWire graph changes...\n");
    fflush(stdout);


    /*
     * Enter the event loop.
     *
     * From here on, PipeWire wakes us when something interesting
     * happens. We don't need a polling loop.
     */
    pw_main_loop_run(loop);


    /*
     * Cleanup.
     *
     * We will eventually make shutdown handling explicit.
     */
    pw_proxy_destroy((struct pw_proxy *)registry);
    pw_core_disconnect(core);
    pw_context_destroy(context);
    pw_main_loop_destroy(loop);

    return 0;
}
