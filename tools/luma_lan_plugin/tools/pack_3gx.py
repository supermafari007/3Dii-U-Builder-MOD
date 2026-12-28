"""Packs an ARM11 ELF linked at 0x07000100 into a valid Luma3DS 3GX$0002 (.3gx) plugin."""
import struct
import subprocess
import sys
from pathlib import Path


def extract_section(objcopy: str, elf: Path, section: str, out: Path) -> bytes:
    subprocess.run([objcopy, "-O", "binary", "-j", section, str(elf), str(out)], check=True)
    return out.read_bytes() if out.is_file() else b""


def get_bss_size(objdump: str, elf: Path) -> int:
    txt = subprocess.check_output([objdump, "-h", str(elf)], text=True)
    for ln in txt.splitlines():
        parts = ln.split()
        if len(parts) >= 3 and parts[1] == ".bss":
            return int(parts[2], 16)
    return 0


def pack_3gx(elf_path: Path, out_3gx: Path, objcopy: str, objdump: str) -> None:
    tmp = elf_path.parent
    code = extract_section(objcopy, elf_path, ".text", tmp / "_sec_code.bin")
    rodata = extract_section(objcopy, elf_path, ".rodata", tmp / "_sec_rodata.bin")
    data = extract_section(objcopy, elf_path, ".data", tmp / "_sec_data.bin")
    bss_size = get_bss_size(objdump, elf_path)

    for p in (tmp / "_sec_code.bin", tmp / "_sec_rodata.bin", tmp / "_sec_data.bin"):
        if p.exists():
            p.unlink()

    author = b"supermafari007\0"
    title = b"3Dii-U LAN Bridge\0"
    summary = b"Direct LAN UDS Bridge (Wii U <-> 3DS, UDP 24873)\0"
    desc = b"Bridges nwm::UDS local multiplayer over router Wi-Fi to Wii U 3Dii-U Builder MOD v2.4.0+.\0"

    # Luma3DS 3GX$0002 Header layout (120 bytes fixed header before string blobs)
    # magic(8) + version(4) + reserved(4)
    # + infos: 8x u32 (authorLen, authorOff, titleLen, titleOff, summaryLen, summaryOff, descLen, descOff) + flags(4) + exeLoadChecksum(4) + builtInLoadExeArgs(16)
    # + targets: count(4) + titlesOff(4)
    # + symtable: nbSymbols(4) + symbolsOff(4) + nameTableOff(4)
    # + executable: codeOff, rodataOff, dataOff, codeSize, rodataSize, dataSize, bssSize, exeLoadFuncOff, swapLoadFuncOff, swapSaveFuncOff (10x u32)
    HEADER_SIZE = 16 + (8 * 4 + 4 + 4 + 16) + 8 + 12 + 40  # 132 bytes

    def align16(v: int) -> int:
        return (v + 15) & ~15

    off = align16(HEADER_SIZE)
    author_off = off; off += len(author)
    title_off = off; off += len(title)
    summary_off = off; off += len(summary)
    desc_off = off; off += len(desc)

    code_off = align16(off); off = code_off + len(code)
    rodata_off = align16(off); off = rodata_off + len(rodata)
    data_off = align16(off); off = data_off + len(data)

    header = bytearray()
    header += b"3GX$0002"
    header += struct.pack("<II", 0x00010100, 0)  # version 1.1.0, reserved
    # 3gx_Infos
    header += struct.pack(
        "<IIIIIIIIII",
        len(author), author_off,
        len(title), title_off,
        len(summary), summary_off,
        len(desc), desc_off,
        0x00000000,  # flags: memoryRegionSize=0 (5MB), compatibility=0 (Any)
        0,           # exeLoadChecksum
    )
    header += b"\0" * 16  # builtInLoadExeArgs[4]
    # 3gx_Targets (count=0 -> universal default.3gx)
    header += struct.pack("<II", 0, 0)
    # 3gx_Symtable (empty)
    header += struct.pack("<III", 0, 0, 0)
    # 3gx_Executable
    header += struct.pack(
        "<IIIIIIIIII",
        code_off, rodata_off, data_off,
        len(code), len(rodata), len(data), bss_size,
        0, 0, 0,
    )
    assert len(header) == HEADER_SIZE

    out = bytearray(align16(off))
    out[0:len(header)] = header
    out[author_off:author_off + len(author)] = author
    out[title_off:title_off + len(title)] = title
    out[summary_off:summary_off + len(summary)] = summary
    out[desc_off:desc_off + len(desc)] = desc
    out[code_off:code_off + len(code)] = code
    out[rodata_off:rodata_off + len(rodata)] = rodata
    out[data_off:data_off + len(data)] = data

    out_3gx.write_bytes(out)
    print(
        f"3GX_PACKED_OK: {out_3gx.name} ({len(out):,} bytes | "
        f"code={len(code)} rodata={len(rodata)} data={len(data)} bss={bss_size})"
    )


if __name__ == "__main__":
    pack_3gx(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4])
