/*
 * MultiSpeaker — Native PipeWire Backend
 *
 * Public interface between the MultiSpeaker application and
 * the native PipeWire graph layer.
 *
 * Design principle:
 *
 *     MultiSpeaker Core
 *            │
 *            ▼
 *     This interface
 *            │
 *            ▼
 *        PipeWire
 *
 * The application should not need to know how PipeWire's
 * registry, nodes, ports or links are implemented.
 */

#ifndef MULTISPEAKER_PIPEWIRE_H
#define MULTISPEAKER_PIPEWIRE_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif


/*
 * Represents an audio output discovered in the PipeWire graph.
 *
 * The object ID belongs to PipeWire and is only valid for the
 * lifetime of that PipeWire global object.
 */
typedef struct {
    uint32_t id;

    /*
     * Stable PipeWire node name.
     *
     * Example:
     *
     * alsa_output....Speaker__sink
     */
    const char *name;

    /*
     * Human-readable description supplied by PipeWire.
     */
    const char *description;
} MSOutput;


/*
 * Callback invoked when an audio output appears.
 *
 * IMPORTANT:
 * The strings passed to the callback are owned by the backend.
 * The caller must copy them if it needs them after the callback
 * returns.
 */
typedef void (*MSOutputAddedCallback)(const MSOutput *output,
                                      void *userdata);


/*
 * Callback invoked when an audio output disappears.
 */
typedef void (*MSOutputRemovedCallback)(uint32_t id,
                                        void *userdata);


/*
 * Opaque backend object.
 *
 * The application doesn't need to know its internal structure.
 */
typedef struct MSPipeWire MSPipeWire;


/*
 * Create a PipeWire backend.
 *
 * Returns NULL if the PipeWire connection cannot be established.
 */
MSPipeWire *ms_pipewire_new(void);


/*
 * Destroy the backend and release all PipeWire resources.
 */
void ms_pipewire_free(MSPipeWire *backend);


/*
 * Register callbacks for device discovery.
 */
void ms_pipewire_set_callbacks(
    MSPipeWire *backend,
    MSOutputAddedCallback added,
    MSOutputRemovedCallback removed,
    void *userdata
);


/*
 * Start listening for PipeWire graph events.
 *
 * This function runs the backend event loop.
 *
 * We will later integrate this with the application's main
 * event loop so MultiSpeaker does not need a separate process.
 */
int ms_pipewire_run(MSPipeWire *backend);


/*
 * Request the PipeWire event loop to stop.
 */
void ms_pipewire_stop(MSPipeWire *backend);


#ifdef __cplusplus
}
#endif

#endif /* MULTISPEAKER_PIPEWIRE_H */
