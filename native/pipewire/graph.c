/*
 * MultiSpeaker — PipeWire Graph
 *
 * This module observes the PipeWire registry and exposes only
 * the audio-output information that MultiSpeaker needs.
 *
 * IMPORTANT:
 *
 * This module does NOT process audio.
 * It does NOT create audio buffers.
 * It does NOT poll PipeWire.
 *
 * PipeWire tells us when the graph changes.
 *
 *     PipeWire Registry
 *            │
 *       ┌────┴────┐
 *       │         │
 *    global    global_remove
 *       │         │
 *       ▼         ▼
 *    output     output removed
 *       │         │
 *       └────┬────┘
 *            ▼
 *      MultiSpeaker
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <pipewire/pipewire.h>
#include <spa/utils/dict.h>

#include "multispeaker_pipewire.h"


struct MSPipeWire {
    struct pw_main_loop *loop;
    struct pw_context *context;
    struct pw_core *core;
    struct pw_registry *registry;

    struct spa_hook registry_listener;

    MSOutputAddedCallback output_added;
    MSOutputRemovedCallback output_removed;

    void *userdata;
};


/*
 * Determine whether a PipeWire global object is an audio sink.
 *
 * We deliberately use media.class rather than guessing from names
 * such as "Speaker", "HDMI", "Bluetooth", etc.
 *
 * This is what makes the backend distro/device independent.
 */
static int
is_audio_sink(const struct spa_dict *props)
{
    const char *media_class;

    if (props == NULL)
        return 0;

    media_class = spa_dict_lookup(
        props,
        PW_KEY_MEDIA_CLASS
    );

    if (media_class == NULL)
        return 0;

    return strcmp(media_class, "Audio/Sink") == 0;
}


/*
 * PipeWire registry callback.
 *
 * This is called for every object currently known to PipeWire and
 * whenever a new object appears.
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
    MSPipeWire *backend = data;

    /*
     * We only care about PipeWire Nodes.
     *
     * Ports, clients, modules, factories, metadata, etc. are
     * implementation details for other parts of the graph.
     */
    if (type == NULL ||
        strcmp(type, PW_TYPE_INTERFACE_Node) != 0)
        return;

    /*
     * Only Audio/Sink nodes represent potential physical output
     * devices for our first discovery layer.
     */
    if (!is_audio_sink(props))
        return;

    const char *name = spa_dict_lookup(
        props,
        PW_KEY_NODE_NAME
    );

    const char *description = spa_dict_lookup(
        props,
        PW_KEY_NODE_DESCRIPTION
    );

    /*
     * PipeWire guarantees that the property dictionary belongs
     * to the registry object.
     *
     * The callback consumer should copy these strings if it wants
     * to keep them.
     */
    MSOutput output = {
        .id = id,
        .name = name,
        .description = description
    };

    if (backend->output_added != NULL) {
        backend->output_added(
            &output,
            backend->userdata
        );
    }
}


/*
 * PipeWire registry removal callback.
 */
static void
registry_global_remove(
    void *data,
    uint32_t id)
{
    MSPipeWire *backend = data;

    /*
     * We don't know whether this ID was an audio sink here.
     *
     * The higher-level registry will decide whether it has an
     * output associated with this object ID.
     */
    if (backend->output_removed != NULL) {
        backend->output_removed(
            id,
            backend->userdata
        );
    }
}


/*
 * Create the PipeWire backend.
 */
MSPipeWire *
ms_pipewire_new(void)
{
    MSPipeWire *backend;

    backend = calloc(
        1,
        sizeof(*backend)
    );

    if (backend == NULL)
        return NULL;


    /*
     * PipeWire library initialization is normally safe to call
     * once per process.
     */
    pw_init(NULL, NULL);


    /*
     * Create the event loop used to receive graph notifications.
     */
    backend->loop = pw_main_loop_new(NULL);

    if (backend->loop == NULL)
        goto error;


    /*
     * Create the PipeWire client context.
     */
    backend->context = pw_context_new(
        pw_main_loop_get_loop(backend->loop),
        NULL,
        0
    );

    if (backend->context == NULL)
        goto error;


    /*
     * Connect to the user's PipeWire server.
     */
    backend->core = pw_context_connect(
        backend->context,
        NULL,
        0
    );

    if (backend->core == NULL)
        goto error;


    /*
     * Obtain the global registry.
     */
    backend->registry = pw_core_get_registry(
        backend->core,
        PW_VERSION_REGISTRY,
        0
    );

    if (backend->registry == NULL)
        goto error;


    /*
     * Subscribe to registry changes.
     */
    static const struct pw_registry_events registry_events = {
        PW_VERSION_REGISTRY_EVENTS,
        .global = registry_global,
        .global_remove = registry_global_remove
    };

    pw_registry_add_listener(
        backend->registry,
        &backend->registry_listener,
        &registry_events,
        backend
    );


    return backend;


error:

    ms_pipewire_free(backend);
    return NULL;
}


/*
 * Destroy the backend.
 */
void
ms_pipewire_free(MSPipeWire *backend)
{
    if (backend == NULL)
        return;

    /*
     * Stop the event loop first.
     */
    if (backend->loop != NULL)
        pw_main_loop_quit(backend->loop);


    if (backend->registry != NULL)
        pw_proxy_destroy(
            (struct pw_proxy *)backend->registry
        );


    if (backend->core != NULL)
        pw_core_disconnect(
            backend->core
        );


    if (backend->context != NULL)
        pw_context_destroy(
            backend->context
        );


    if (backend->loop != NULL)
        pw_main_loop_destroy(
            backend->loop
        );


    free(backend);
}


/*
 * Register application callbacks.
 */
void
ms_pipewire_set_callbacks(
    MSPipeWire *backend,
    MSOutputAddedCallback added,
    MSOutputRemovedCallback removed,
    void *userdata)
{
    if (backend == NULL)
        return;

    backend->output_added = added;
    backend->output_removed = removed;
    backend->userdata = userdata;
}


/*
 * Run the PipeWire event loop.
 */
int
ms_pipewire_run(MSPipeWire *backend)
{
    if (backend == NULL ||
        backend->loop == NULL)
        return -1;

    pw_main_loop_run(
        backend->loop
    );

    return 0;
}


/*
 * Stop the PipeWire event loop.
 */
void
ms_pipewire_stop(MSPipeWire *backend)
{
    if (backend == NULL ||
        backend->loop == NULL)
        return;

    pw_main_loop_quit(
        backend->loop
    );
}
