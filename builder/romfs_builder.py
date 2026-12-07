"""Exact-size 3DS Level-3 RomFS metadata builder for CTGP-7 Native Wii U.

Produces:
  - romfs_meta.bin: 100% valid 3DS Level-3 RomFS metadata block (header + dir/file
    hash & metadata tables) containing:
      * ALL vanilla MK7 files with their EXACT original relative offsets & sizes
      * ALL CTGP-7 custom files (97 courses, 176 music streams, 93 characters,
        35 karts, UI assets) as real RomFS entries with their EXACT real sizes
  - ext_files.txt: Sorted table of `<abs_off> <exact_size> <rel_host_path>` for
    fs.cpp to serve extended files directly from content/ctgp7/ with ZERO
    virtual-size padding and ZERO freezes.
"""
from __future__ import annotations

import os
import struct
from pathlib import Path
from typing import Dict, List, Tuple


def _hash_table_size(n: int) -> int:
    if n < 3:
        return 3
    if n < 19:
        return n | 1
    c = n | 1
    while (
        c % 2 == 0 or c % 3 == 0 or c % 5 == 0 or c % 7 == 0
        or c % 11 == 0 or c % 13 == 0 or c % 17 == 0
    ):
        c += 2
    return c


def _romfs_hash(parent_off: int, name_u16: bytes) -> int:
    # 3DS Level-3 RomFS path hash seed is decimal 123456789 (0x075BCD15)
    h = (parent_off ^ 123456789) & 0xFFFFFFFF
    for i in range(0, len(name_u16), 2):
        ch = struct.unpack_from('<H', name_u16, i)[0]
        h = (((h >> 5) | ((h << 27) & 0xFFFFFFFF)) ^ ch) & 0xFFFFFFFF
    return h


def _align(v: int, a: int) -> int:
    return (v + a - 1) & ~(a - 1)


def read_vanilla_romfs(romfs_path: Path) -> Tuple[int, int, Dict[str, Tuple[int, int]]]:
    """Return (vanilla_data_off, vanilla_data_len, {romfs_path: (rel_off, size)})."""
    fsize = romfs_path.stat().st_size
    with open(romfs_path, 'rb') as f:
        hdr = f.read(0x28)
        if len(hdr) < 0x28:
            raise ValueError('romfs.bin too small')
        hdr_len = struct.unpack_from('<I', hdr, 0)[0]
        if hdr_len != 0x28:
            raise ValueError(f'Unexpected Level-3 RomFS header len 0x{hdr_len:X}')
        _, _, _, dm_off, dm_sz, _, _, fm_off, fm_sz, data_off = struct.unpack_from('<10I', hdr, 0)
        f.seek(dm_off)
        dm = f.read(dm_sz)
        f.seek(fm_off)
        fm = f.read(fm_sz)

    entries: Dict[str, Tuple[int, int]] = {}

    def walk(d_off: int, prefix: str) -> None:
        first_child = struct.unpack_from('<I', dm, d_off + 8)[0]
        first_file = struct.unpack_from('<I', dm, d_off + 12)[0]

        fl = first_file
        while fl != 0xFFFFFFFF:
            next_sib = struct.unpack_from('<I', fm, fl + 4)[0]
            fo, sz = struct.unpack_from('<QQ', fm, fl + 8)
            nlen = struct.unpack_from('<I', fm, fl + 28)[0]
            fname = fm[fl + 32: fl + 32 + nlen].decode('utf-16le', errors='replace')
            entries[f'{prefix}/{fname}'] = (fo, sz)
            fl = next_sib

        ch = first_child
        while ch != 0xFFFFFFFF:
            next_sib = struct.unpack_from('<I', dm, ch + 4)[0]
            nlen = struct.unpack_from('<I', dm, ch + 20)[0]
            dname = dm[ch + 24: ch + 24 + nlen].decode('utf-16le', errors='replace')
            walk(ch, f'{prefix}/{dname}')
            ch = next_sib

    walk(0, '')
    vanilla_data_len = max(0, fsize - data_off)
    return data_off, vanilla_data_len, entries


class _DirNode:
    __slots__ = ('name', 'parent', 'children', 'files', 'meta_off')

    def __init__(self, name: str, parent: '_DirNode | None' = None):
        self.name = name
        self.parent = parent
        self.children: Dict[str, '_DirNode'] = {}
        self.files: Dict[str, Tuple[int, int]] = {}  # name -> (rel_data_off, exact_size)
        self.meta_off = 0


def build_extended_romfs_meta(
    vanilla_romfs_path: Path,
    extra_files: Dict[str, Tuple[int, str]],
    out_meta_path: Path,
    out_ext_path: Path,
) -> Tuple[int, int, int]:
    """Build romfs_meta.bin and ext_files.txt.

    Args:
        vanilla_romfs_path: Path to vanilla MK7 romfs.bin
        extra_files: Map of romfs_path (e.g. '/Course/Ctgp_AutumnForest.szs' or
                     '/UI/no_archive/boot/clogo_l.bclim') -> (exact_size, rel_host_path)
                     relative to content/ctgp7/.
        out_meta_path: Destination for romfs_meta.bin
        out_ext_path: Destination for ext_files.txt

    Returns:
        (vanilla_count, added_or_replaced_count, new_data_off)
    """
    vanilla_data_off, vanilla_data_len, vanilla_entries = read_vanilla_romfs(vanilla_romfs_path)

    # First pass: assign relative data offsets for all extra_files AFTER vanilla_data_len
    cur_rel_off = _align(vanilla_data_len, 0x1000)
    merged: Dict[str, Tuple[int, int]] = dict(vanilla_entries)
    ext_records: List[Tuple[int, int, str]] = []  # (rel_data_off, exact_size, rel_host_path)

    for rpath in sorted(extra_files.keys()):
        exact_sz, rel_host = extra_files[rpath]
        if exact_sz <= 0:
            continue
        norm = rpath if rpath.startswith('/') else ('/' + rpath)
        merged[norm] = (cur_rel_off, exact_sz)
        ext_records.append((cur_rel_off, exact_sz, rel_host))
        cur_rel_off = _align(cur_rel_off + exact_sz, 0x1000)

    # Build directory tree
    root = _DirNode('')
    for full_path, (rel_off, sz) in merged.items():
        parts = [p for p in full_path.split('/') if p]
        if not parts:
            continue
        node = root
        for d in parts[:-1]:
            nxt = node.children.get(d)
            if nxt is None:
                nxt = _DirNode(d, node)
                node.children[d] = nxt
            node = nxt
        node.files[parts[-1]] = (rel_off, sz)

    # Flatten dirs & files in deterministic order and compute metadata offsets
    all_dirs: List[_DirNode] = []

    def collect_dirs(n: _DirNode) -> None:
        all_dirs.append(n)
        for k in sorted(n.children.keys()):
            collect_dirs(n.children[k])

    collect_dirs(root)

    dir_off = 0
    for d in all_dirs:
        d.meta_off = dir_off
        nbytes = len(d.name.encode('utf-16le'))
        dir_off += _align(0x18 + nbytes, 4)

    file_entries: List[Tuple[int, _DirNode, str, int, int]] = []  # (meta_off, parent_dir, name, rel_off, sz)
    file_off = 0
    for d in all_dirs:
        for fname in sorted(d.files.keys()):
            rel_off, sz = d.files[fname]
            file_entries.append((file_off, d, fname, rel_off, sz))
            nbytes = len(fname.encode('utf-16le'))
            file_off += _align(0x20 + nbytes, 4)

    dir_hash_cnt = _hash_table_size(len(all_dirs))
    file_hash_cnt = _hash_table_size(len(file_entries))
    dir_hash = [0xFFFFFFFF] * dir_hash_cnt
    file_hash = [0xFFFFFFFF] * file_hash_cnt

    # Pre-index first_child, next_sibling for dirs
    first_child_map: Dict[int, int] = {}
    next_dir_sib: Dict[int, int] = {}
    for d in all_dirs:
        kids = [d.children[k] for k in sorted(d.children.keys())]
        first_child_map[d.meta_off] = kids[0].meta_off if kids else 0xFFFFFFFF
        for i, kid in enumerate(kids):
            next_dir_sib[kid.meta_off] = kids[i + 1].meta_off if i + 1 < len(kids) else 0xFFFFFFFF
    next_dir_sib[0] = 0xFFFFFFFF

    # Pre-index first_file, next_sibling for files
    first_file_map: Dict[int, int] = {d.meta_off: 0xFFFFFFFF for d in all_dirs}
    next_file_sib: Dict[int, int] = {}
    files_by_dir: Dict[int, List[int]] = {}
    for foff, parent, _, _, _ in file_entries:
        files_by_dir.setdefault(parent.meta_off, []).append(foff)
    for doff, flist in files_by_dir.items():
        first_file_map[doff] = flist[0]
        for i, foff in enumerate(flist):
            next_file_sib[foff] = flist[i + 1] if i + 1 < len(flist) else 0xFFFFFFFF

    # Emit dir metadata + populate dir hash table
    dir_meta = bytearray(dir_off)
    for d in all_dirs:
        parent_off = d.parent.meta_off if d.parent is not None else 0
        name_u16 = d.name.encode('utf-16le')
        h = _romfs_hash(parent_off, name_u16) % dir_hash_cnt
        next_hash = dir_hash[h]
        dir_hash[h] = d.meta_off
        struct.pack_into(
            '<6I', dir_meta, d.meta_off,
            parent_off,
            next_dir_sib[d.meta_off],
            first_child_map[d.meta_off],
            first_file_map[d.meta_off],
            next_hash,
            len(name_u16),
        )
        dir_meta[d.meta_off + 0x18: d.meta_off + 0x18 + len(name_u16)] = name_u16

    # Emit file metadata + populate file hash table
    file_meta = bytearray(file_off)
    for foff, parent, fname, rel_off, sz in file_entries:
        parent_off = parent.meta_off
        name_u16 = fname.encode('utf-16le')
        h = _romfs_hash(parent_off, name_u16) % file_hash_cnt
        next_hash = file_hash[h]
        file_hash[h] = foff
        struct.pack_into(
            '<IIQQII', file_meta, foff,
            parent_off,
            next_file_sib[foff],
            rel_off,
            sz,
            next_hash,
            len(name_u16),
        )
        file_meta[foff + 0x20: foff + 0x20 + len(name_u16)] = name_u16

    # Assemble header + tables
    dir_hash_bytes = struct.pack(f'<{dir_hash_cnt}I', *dir_hash)
    file_hash_bytes = struct.pack(f'<{file_hash_cnt}I', *file_hash)

    dir_hash_off = 0x28
    dir_meta_off = _align(dir_hash_off + len(dir_hash_bytes), 4)
    file_hash_off = _align(dir_meta_off + len(dir_meta), 4)
    file_meta_off = _align(file_hash_off + len(file_hash_bytes), 4)
    new_data_off = _align(file_meta_off + len(file_meta), 0x1000)

    hdr = struct.pack(
        '<10I',
        0x28,
        dir_hash_off, len(dir_hash_bytes),
        dir_meta_off, len(dir_meta),
        file_hash_off, len(file_hash_bytes),
        file_meta_off, len(file_meta),
        new_data_off,
    )

    meta_buf = bytearray(new_data_off)
    meta_buf[0:0x28] = hdr
    meta_buf[dir_hash_off: dir_hash_off + len(dir_hash_bytes)] = dir_hash_bytes
    meta_buf[dir_meta_off: dir_meta_off + len(dir_meta)] = dir_meta
    meta_buf[file_hash_off: file_hash_off + len(file_hash_bytes)] = file_hash_bytes
    meta_buf[file_meta_off: file_meta_off + len(file_meta)] = file_meta

    out_meta_path.parent.mkdir(parents=True, exist_ok=True)
    out_meta_path.write_bytes(meta_buf)

    # Write ext_files.txt with exact metadata header + sorted absolute offsets
    lines = [
        f'META {new_data_off} {vanilla_data_off} {vanilla_data_len} {new_data_off + cur_rel_off}'
    ]
    for rel_off, exact_sz, rel_host in ext_records:
        abs_off = new_data_off + rel_off
        lines.append(f'{abs_off} {exact_sz} {rel_host}')
    out_ext_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')

    return len(vanilla_entries), len(ext_records), new_data_off
