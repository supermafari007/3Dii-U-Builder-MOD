#pragma once
/*
 * 3Dii-U LAN Bridge — nwm::UDS HLE State Machine for Nintendo 3DS
 * Translates 3DS game nwm::UDS IPC calls to/from 3DIIU-LAN v1 (UDP 24873)
 * frames compatible with Wii U 3Dii-U Builder MOD v2.4.0+.
 */
#include "lan_proto.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define UDS_HLE_MAX_NODES   16
#define UDS_HLE_MAX_BINDS   16
#define UDS_HLE_MAX_BEACONS 16
#define UDS_HLE_RING_CAP    32
#define UDS_VIRTUAL_HANDLE  0x7F3D0001u

typedef void (*uds_hle_tx_fn)(const d3iiu_lan_frame_t *frame);
typedef void (*uds_hle_signal_fn)(uint32_t event_handle);
typedef uint32_t (*uds_hle_create_event_fn)(void);
typedef uint64_t (*uds_hle_now_ms_fn)(void);

typedef struct {
    uds_hle_tx_fn tx_cb;
    uds_hle_signal_fn signal_cb;
    uds_hle_create_event_fn create_event_cb;
    uds_hle_now_ms_fn now_ms_cb;
    uint64_t title_id;
    uint8_t local_mac[6];
} uds_hle_hooks_t;

void uds_hle_init(const uds_hle_hooks_t *hooks);
void uds_hle_reset(void);

/* Called when a 3DIIU-LAN v1 WifiPacket arrives from a Wii U or another 3DS. */
void uds_hle_on_lan_frame(const d3iiu_lan_frame_t *frame);

/* Periodic tick (call every ~10ms from worker thread to rebroadcast host beacon & expire stale beacons). */
void uds_hle_tick(uint64_t now_ms);

/* Intercepted nwm::UDS IPC dispatcher (operates directly on ARM11 TLS cmdbuf[0..63]).
 * Returns 0 (OS_SUCCESS) when handled. */
int32_t uds_hle_handle_ipc(uint32_t *cmdbuf);

/* Introspection helpers for unit tests / status overlay. */
uint32_t uds_hle_get_status(void);
uint32_t uds_hle_get_beacon_count(void);
uint32_t uds_hle_get_node_count(void);

#ifdef __cplusplus
}
#endif
