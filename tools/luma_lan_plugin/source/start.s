    .section .text.start, "ax", %progbits
    .arm
    .align 2
    .global _start
_start:
    push    {r0-r12, lr}

    /* Zero .bss section */
    ldr     r0, =__bss_start__
    ldr     r1, =__bss_end__
    mov     r2, #0
1:
    cmp     r0, r1
    strlo   r2, [r0], #4
    blo     1b

    /* Launch 3Dii-U LAN Bridge background worker & install nwm::UDS hook */
    bl      plugin_main

    pop     {r0-r12, pc}
