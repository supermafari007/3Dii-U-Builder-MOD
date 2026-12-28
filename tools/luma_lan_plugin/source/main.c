/*
 * 3Dii-U LAN Bridge — Luma3DS .3gx Plugin Entry Point (v1.1.0)
 *
 * Bridges Nintendo 3DS local multiplayer (nwm::UDS) over normal router Wi-Fi
 * (soc:u UDP 24873, protocol 3DIIU-LAN v1) directly to Wii U consoles running
 * 3Dii-U Builder MOD v2.4.0+ with Local LAN Multiplayer enabled.
 */
#include "lan_proto.h"
#include "lan_socket_3ds.h"
#include "svc_hook_3ds.h"
#include "uds_hle.h"
#include <string.h>

#ifdef _3DS
#include <3ds.h>

static volatile bool g_running = true;
static Thread g_worker = NULL;

static void on_lan_rx(const d3iiu_lan_frame_t *frame, uint32_t from_ipv4_be) {
    (void)from_ipv4_be;
    uds_hle_on_lan_frame(frame);
}

static void on_uds_tx(const d3iiu_lan_frame_t *frame) {
    if (!frame) return;
    const bool bcast = (frame->flags & D3IIU_FLAG_BROADCAST) != 0;
    d3iiu_soc_send(frame->packet_type, frame->channel, frame->dst_mac, bcast, frame->payload, frame->payload_len);
}

static void on_signal_event(uint32_t handle) {
    if (handle) svcSignalEvent((Handle)handle);
}

static uint32_t on_create_event(void) {
    Handle h = 0;
    if (R_SUCCEEDED(svcCreateEvent(&h, RESET_ONESHOT))) {
        return (uint32_t)h;
    }
    return 0;
}

static uint64_t on_now_ms(void) {
    return osGetTime();
}

static void derive_3ds_mac(uint8_t out[6]) {
    uint64_t ticks = svcGetSystemTick();
    out[0] = 0x02;
    out[1] = 0x3D;
    out[2] = (uint8_t)((ticks >> 24) & 0xFF);
    out[3] = (uint8_t)((ticks >> 16) & 0xFF);
    out[4] = (uint8_t)((ticks >> 8) & 0xFF);
    out[5] = (uint8_t)(ticks & 0xFF);
}

static void lan_worker_thread(void *arg) {
    uint64_t title_id = *(uint64_t *)arg;
    uint8_t mac[6];
    derive_3ds_mac(mac);

    uds_hle_hooks_t h;
    memset(&h, 0, sizeof(h));
    h.tx_cb = on_uds_tx;
    h.signal_cb = on_signal_event;
    h.create_event_cb = on_create_event;
    h.now_ms_cb = on_now_ms;
    h.title_id = title_id;
    memcpy(h.local_mac, mac, 6);
    uds_hle_init(&h);

    /* Install ARM11 svcSendSyncRequest hook for nwm::UDS */
    svc_hook_3ds_install();

    if (!d3iiu_soc_init(title_id, "Nintendo 3DS", mac, on_lan_rx)) {
        return;
    }
    while (g_running) {
        uint64_t now = osGetTime();
        d3iiu_soc_poll(now);
        uds_hle_tick(now);
        svcSleepThread(6000000LL); /* 6 ms cadence matching Wii U LanTransport */
    }
    d3iiu_soc_shutdown();
}

/* Luma3DS .3gx entry point called from source/start.s */
void plugin_main(void) {
    static uint64_t title_id = 0;
    APT_GetProgramID(&title_id);
    g_worker = threadCreate(lan_worker_thread, &title_id, 0x6000, 0x30, -2, false);
    /* Return immediately so the 3DS game boots normally while g_worker runs in background */
}

int main(void) {
    plugin_main();
    return 0;
}
#else
int main(void) { return 0; }
#endif
