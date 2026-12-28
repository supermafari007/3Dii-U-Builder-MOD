/* Linker script for standalone Luma3DS 3GX$0002 plugin at 0x07000100 */
OUTPUT_FORMAT("elf32-littlearm", "elf32-bigarm", "elf32-littlearm")
OUTPUT_ARCH(arm)
ENTRY(_start)

SECTIONS
{
    . = 0x07000100;

    .text : ALIGN(4) {
        __code_start__ = .;
        KEEP(*(.text.start))
        *(.text .text.*)
        *(.gnu.linkonce.t.*)
        . = ALIGN(4);
        __code_end__ = .;
    }

    .rodata : ALIGN(0x1000) {
        __rodata_start__ = .;
        *(.rodata .rodata.*)
        *(.gnu.linkonce.r.*)
        . = ALIGN(4);
        __rodata_end__ = .;
    }

    .data : ALIGN(0x1000) {
        __data_start__ = .;
        *(.data .data.*)
        *(.gnu.linkonce.d.*)
        . = ALIGN(4);
        __data_end__ = .;
    }

    .bss : ALIGN(4) {
        __bss_start__ = .;
        *(.bss .bss.*)
        *(COMMON)
        . = ALIGN(8);
        __bss_end__ = .;
        __end__ = .;
    }

    __tls_start = .;
    __tls_end = .;
    __tdata_lma = .;
    __tdata_lma_end = .;
    __tdata_align = 8;
    __service_ptr = 0;

    /DISCARD/ : {
        *(.ARM.exidx*)
        *(.ARM.extab*)
        *(.comment)
        *(.note*)
    }
}
