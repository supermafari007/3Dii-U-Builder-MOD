#pragma once
/*
 * ARM11 userland svcSendSyncRequest (0xEF000032) hook for Luma3DS .3gx plugins.
 * Intercepts srv:GetServiceHandle("nwm::UDS") -> returns UDS_VIRTUAL_HANDLE,
 * and dispatches all subsequent IPC commands on UDS_VIRTUAL_HANDLE to uds_hle.
 */
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Scans the loaded 3DS game's .text segment (0x00100000..) for svcSendSyncRequest
 * wrappers (svc 0x32; bx lr) and redirects them to our nwm::UDS interceptor. */
bool svc_hook_3ds_install(void);

/* Hook target called instead of raw svcSendSyncRequest(handle). */
int32_t d3iiu_svc_sync_request_hook(uint32_t session_handle);

#ifdef __cplusplus
}
#endif
