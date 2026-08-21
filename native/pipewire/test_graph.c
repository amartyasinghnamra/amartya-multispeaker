/*
 * MultiSpeaker — PipeWire Graph Test
 *
 * This program exists only to verify our native backend.
 *
 * It does not create or modify audio.
 * It simply prints the audio outputs discovered by PipeWire
 * and reports when one disappears.
 */

#include <stdio.h>

#include "multispeaker_pipewire.h"


static void
output_added(
    const MSOutput *output,
    void *userdata)
{
    (void)userdata;

    printf(
        "ADDED   id=%u  name=%s  description=%s\n",
        output->id,
        output->name != NULL ? output->name : "(unknown)",
        output->description != NULL
            ? output->description
            : "(unknown)"
    );

    fflush(stdout);
}


static void
output_removed(
    uint32_t id,
    void *userdata)
{
    (void)userdata;

    printf(
        "REMOVED id=%u\n",
        id
    );

    fflush(stdout);
}


int
main(void)
{
    MSPipeWire *backend;


    printf("MultiSpeaker graph test\n");
    printf("Connecting to PipeWire...\n");


    backend = ms_pipewire_new();

    if (backend == NULL) {
        fprintf(
            stderr,
            "Failed to initialize PipeWire backend.\n"
        );

        return 1;
    }


    ms_pipewire_set_callbacks(
        backend,
        output_added,
        output_removed,
        NULL
    );


    printf("Listening for audio-output changes...\n");
    fflush(stdout);


    /*
     * This enters PipeWire's event loop.
     *
     * Existing Audio/Sink nodes will arrive through the
     * registry callback, and future additions/removals will
     * arrive as events.
     */
    ms_pipewire_run(backend);


    ms_pipewire_free(backend);

    return 0;
}
