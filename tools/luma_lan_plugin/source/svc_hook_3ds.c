#include "svc_hook_3ds.h"
#include "uds_hle.h"
#include <string.h>

#ifdef _3DS
#include <3ds.h>

/* Raw svcSendSyncRequest without going through any patched game wrapper. */
static inline Result raw_svc_send_sync_request(Handle session) {
    register Handle r0 __asm__("r0") = session;
    __asm__ volatile("svc 0x32" : "+r"(r0) :: "r1", "r2", "r3", "r12", "memory");
    return (Result)r0;
}

/* Flush ARM11 instruction/data caches after patching game .text. */
static void flush_icache_range(uint32_t addr, uint32_t size) {
    svcInvalidateProcessDataCache(CUR_PROCESS_HANDLE, addr, size);
    svcFlushProcessDataCache(CUR_PROCESS_HANDLE, addr, size);
}

int32_t d3iiu_svc_sync_request_hook(uint32_t session_handle) {
    uint32_t *cmdbuf = getThreadCommandBuffer();

    /* 1. Fast path: virtual nwm::UDS handle -> handle completely in UDS HLE */
    if (session_handle == UDS_VIRTUAL_HANDLE) {
        return uds_hle_handle_ipc(cmdbuf);
    }

    /* 2. Intercept srv:GetServiceHandle (cmd 0x00050100) for "nwm::UDS" */
    if ((cmdbuf[0] & 0xFFFF0000u) == 0x00050000u && cmdbuf[3] == 8u) {
        if (memcmp(&cmdbuf[1], "nwm::UDS", 8) == 0) {
            cmdbuf[0] = 0x00050040u;
            cmdbuf[1] = 0; /* Result OK */
            cmdbuf[2] = 0; /* Move handle descriptor */
            cmdbuf[3] = UDS_VIRTUAL_HANDLE;
            return 0;
        }
    }

    /* 3. Every other service executes untouched via raw svc 0x32 */
    return (int32_t)raw_svc_send_sync_request((Handle)session_handle);
}

bool svc_hook_3ds_install(void) {
    /* Query game .text memory region starting at 0x00100000 */
    MemInfo mem_info;
    PageInfo page_info;
    if (R_FAILED(svcQueryMemory(&mem_info, &page_info, 0x00100000u))) {
        return false;
    }
    if (mem_info.size == 0 || mem_info.base_addr != 0x00100000u) {
        return false;
    }

    /* Ensure .text is temporarily RWX via Luma3DS plugin permissions */
    svcControlProcessMemory(CUR_PROCESS_HANDLE, mem_info.base_addr, 0, mem_info.size,
                            MEMOP_PROT, MEMPERM_READ | MEMPERM_WRITE | MEMPERM_EXECUTE);

    uint32_t *code = (uint32_t *)mem_info.base_addr;
    uint32_t words = mem_info.size / 4u;
    uint32_t patched = 0;

    /* Match standard ARM11 svcSendSyncRequest stub:
     *   [i]   0xEF000032  (svc 0x32)
     *   [i+1] 0xE12FFF1E  (bx lr)
     * Replace with 2-word absolute jump:
     *   [i]   0xE51FF004  (ldr pc, [pc, #-4])
     *   [i+1] &d3iiu_svc_sync_request_hook
     */
    const uint32_t target = (uint32_t)(uintptr_t)&d3iiu_svc_sync_request_hook;
    for (uint32_t i = 0; i + 1 < words; i++) {
        if (code[i] == 0xEF000032u && code[i + 1] == 0xE12FFF1Eu) {
            code[i]     = 0xE51FF004u;
            code[i + 1] = target;
            flush_icache_range(mem_info.base_addr + i * 4u, 8u);
            patched++;
        }
    }
    return patched > 0;
}
#else
int32_t d3iiu_svc_sync_request_hook(uint32_t session_handle) {
    (void)session_handle;
    return 0;
}
bool svc_hook_3ds_install(void) { return true; }
#endif
