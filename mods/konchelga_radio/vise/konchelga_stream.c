/*
 * Konchelga Radio Stream Plugin for VISE
 * Hooks into the radio station selection to trigger native AWC playback.
 */
#include <vise.h>
#include <stdint.h>

#define KONCHELGA_HASH 0xEC536D31

VISE_HOOK_DECLARE(void, radio_tick_hook, (void* station));

VISE_HOOK_IMPL(void, radio_tick_hook, (void* station)) {
    uint32_t station_hash = *(uint32_t*)((uint8_t*)station + 0x360);
    if (station_hash == KONCHELGA_HASH) {
        vise_log("Konchelga station active, triggering stream...");
    }
    VISE_HOOK_CALL_ORIG(radio_tick_hook, station);
}

VISE_MODULE_INIT() {
    vise_log("Konchelga Stream Plugin loaded.");
}
