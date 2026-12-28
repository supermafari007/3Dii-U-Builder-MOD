"""CTGP-7 asset inspector & Wii U pack builder for Mario Kart 7.

Extracts all directly usable assets from a CTGP-7 distribution
(``ctgp-7_cia_offline_installer.zip``, ``CTGP-7_Downloader.3dsx``, or an
extracted CTGP-7 folder) into ``/vol/content/ctgp7/`` and writes
``manifest.txt`` so the Wii U runtime can mount:
  - Pack 0: Original Mario Kart 7 (all 32 original tracks untouched)
  - Pack 1..4: All 97 CTGP-7 custom tracks + paired BCSTM music streams
  - Optional UI / Menu Music overlay (16 BCLIM + title/menu BCSTM)
  - Optional Custom Karts overlay (35 BCMDL Body/Tire/Wing models)

Online multiplayer remains disconnected (offline / local only).
"""

from __future__ import annotations

import os
import shutil
import struct
import zipfile
from pathlib import Path
from typing import Callable

import ctgp7_ui
import romfs_builder

# Exact verified MK7 USA v1.2 CourseNameTable order at 0x00678D88 (indices 0..31)
_MK7_COURSE_TABLE_ORDER: tuple[str, ...] = (
    "Gctr_MarioCircuit", "Gctr_RallyCourse", "Gctr_MarineRoad", "Gctr_GlideLake",
    "Gctr_ToadCircuit", "Gctr_SandTown", "Gctr_AdvancedCircuit", "Gctr_DKJungle",
    "Gctr_WuhuIsland1", "Gctr_WuhuIsland2", "Gctr_IceSlider", "Gctr_BowserCastle",
    "Gctr_UnderGround", "Gctr_RainbowRoad", "Gctr_WarioShip", "Gctr_MusicPark",
    "Gwii_CoconutMall", "Gwii_KoopaCape", "Gwii_MapleTreeway", "Gwii_MushroomGorge",
    "Gds_LuigisMansion", "Gds_AirshipFortress", "Gds_DKPass", "Gds_WaluigiPinball",
    "Ggc_DinoDinoJungle", "Ggc_DaisyCruiser", "Gn64_LuigiCircuit", "Gn64_KalimariDesert",
    "Gn64_KoopaTroopaBeach", "Gagb_BowserCastle1", "Gsfc_MarioCircuit2", "Gsfc_RainbowRoad",
)
_MK7_COURSE_TABLE_INDEX: dict[str, int] = {
    name.lower(): idx for idx, name in enumerate(_MK7_COURSE_TABLE_ORDER)
}

# Mario Kart 7 3DS Title IDs -> dedicated Wii U WUP Title IDs (0x1E prefix
# instead of standard 0x1D so CTGP-7 never collides with vanilla MK7 on Wii U).
MK7_TITLE_IDS: dict[str, str] = {
    "0004000000030800": "000500001e030800",  # USA
    "0004000000030700": "000500001e030700",  # EUR
    "0004000000030600": "000500001e030600",  # JPN
}

# Same course->stream alias table used by tools/mk7_romfs_hints.py
_MK7_MUSIC_ALIASES: dict[str, str] = {
    "BAGBBATTLECOURSE1": "BRAGBBATTLE",
    "BDSPALMSHORE": "BRDSBATTLE",
    "BN64BIGDONUT": "BRN64BATTLE",
    "GAGBBOWSERCASTLE1": "CRAGBKOOPACASTLE",
    "GCTRBOWSERCASTLE": "CNKOOPACASTLE",
    "GCTRMARIOCIRCUITDIVIDE": "CNMARIOCIRCUIT",
    "GCTRRALLYCOURSE": "CNRALLYCOURCE",
    "GDSAIRSHIPFORTRESS": "CRDSKILLERSHIP",
    "GDSDKPASS": "CRDSDKSNOWMOUNTAIN",
    "GDSLUIGISMANSION": "CRDSLUIGIMANSION",
    "GN64KALIMARIDESERT": "CRN64KARAKARADESERT",
    "GN64KOOPATROOPABEACH": "CRN64NOKONOKOBEACH",
    "GWIIKOOPACAPE": "CRWIINOKONOKOCAPE",
    "GWIICOCONUTMALL": "CRWIICOCONUTSMALL",
    "GWIIMAPLETREEWAY": "CRWIIMAPLETREEHOUSE",
    "GWIIMUSHROOMGORGE": "CRWIIKINOKOCANYON",
}

# Verified fallback list of the 32 vanilla Mario Kart 7 race courses using
# MK7's real internal RomFS filenames (verified against MK7 v1.2 code.bin).
_FALLBACK_VANILLA_SLOTS: list[tuple[str, str, str]] = [
    ("/Course/Gctr_ToadCircuit.szs", "/Sound/stream/STRM_CN_TOAD_CIRCUIT_N.bcstm", "/Sound/stream/STRM_CN_TOAD_CIRCUIT_F.bcstm"),
    ("/Course/Gctr_RallyCourse.szs", "/Sound/stream/STRM_CN_RALLY_COURCE_N.bcstm", "/Sound/stream/STRM_CN_RALLY_COURCE_F.bcstm"),
    ("/Course/Gctr_MarineRoad.szs", "/Sound/stream/STRM_CN_MARINE_ROAD_N.bcstm", "/Sound/stream/STRM_CN_MARINE_ROAD_F.bcstm"),
    ("/Course/Gctr_SandTown.szs", "/Sound/stream/STRM_CN_SAND_TOWN_N.bcstm", "/Sound/stream/STRM_CN_SAND_TOWN_F.bcstm"),
    ("/Course/Gctr_WuhuIsland1.szs", "/Sound/stream/STRM_CN_WUFU_ISLAND1_N.bcstm", "/Sound/stream/STRM_CN_WUFU_ISLAND1_F.bcstm"),
    ("/Course/Gctr_MarioCircuit.szs", "/Sound/stream/STRM_CN_MARIO_CIRCUIT_N.bcstm", "/Sound/stream/STRM_CN_MARIO_CIRCUIT_F.bcstm"),
    ("/Course/Gctr_MusicPark.szs", "/Sound/stream/STRM_CN_MUSIC_PARK_N.bcstm", "/Sound/stream/STRM_CN_MUSIC_PARK_F.bcstm"),
    ("/Course/Gctr_GlideLake.szs", "/Sound/stream/STRM_CN_GLIDE_LAKE_N.bcstm", "/Sound/stream/STRM_CN_GLIDE_LAKE_F.bcstm"),
    ("/Course/Gctr_UnderGround.szs", "/Sound/stream/STRM_CN_UNDER_GROUND_N.bcstm", "/Sound/stream/STRM_CN_UNDER_GROUND_F.bcstm"),
    ("/Course/Gctr_WarioShip.szs", "/Sound/stream/STRM_CN_WARIO_SHIP_N.bcstm", "/Sound/stream/STRM_CN_WARIO_SHIP_F.bcstm"),
    ("/Course/Gctr_AdvancedCircuit.szs", "/Sound/stream/STRM_CN_ADVANCED_CIRCUIT_N.bcstm", "/Sound/stream/STRM_CN_ADVANCED_CIRCUIT_F.bcstm"),
    ("/Course/Gctr_WuhuIsland2.szs", "/Sound/stream/STRM_CN_WUFU_ISLAND2_N.bcstm", "/Sound/stream/STRM_CN_WUFU_ISLAND2_F.bcstm"),
    ("/Course/Gctr_DKJungle.szs", "/Sound/stream/STRM_CN_DK_JUNGLE_N.bcstm", "/Sound/stream/STRM_CN_DK_JUNGLE_F.bcstm"),
    ("/Course/Gctr_IceSlider.szs", "/Sound/stream/STRM_CN_ICE_SLIDER_N.bcstm", "/Sound/stream/STRM_CN_ICE_SLIDER_F.bcstm"),
    ("/Course/Gctr_BowserCastle.szs", "/Sound/stream/STRM_CN_KOOPA_CASTLE_N.bcstm", "/Sound/stream/STRM_CN_KOOPA_CASTLE_F.bcstm"),
    ("/Course/Gctr_RainbowRoad.szs", "/Sound/stream/STRM_CN_RAINBOW_ROAD_N.bcstm", "/Sound/stream/STRM_CN_RAINBOW_ROAD_F.bcstm"),
    ("/Course/Gn64_LuigiCircuit.szs", "/Sound/stream/STRM_CRN64_LUIGI_CIRCUIT_N.bcstm", "/Sound/stream/STRM_CRN64_LUIGI_CIRCUIT_F.bcstm"),
    ("/Course/Gagb_BowserCastle1.szs", "/Sound/stream/STRM_CRAGB_KOOPA_CASTLE_N.bcstm", "/Sound/stream/STRM_CRAGB_KOOPA_CASTLE_F.bcstm"),
    ("/Course/Gwii_MushroomGorge.szs", "/Sound/stream/STRM_CRWII_KINOKO_CANYON_N.bcstm", "/Sound/stream/STRM_CRWII_KINOKO_CANYON_F.bcstm"),
    ("/Course/Gds_LuigisMansion.szs", "/Sound/stream/STRM_CRDS_LUIGI_MANSION_N.bcstm", "/Sound/stream/STRM_CRDS_LUIGI_MANSION_F.bcstm"),
    ("/Course/Gn64_KoopaTroopaBeach.szs", "/Sound/stream/STRM_CRN64_NOKONOKO_BEACH_N.bcstm", "/Sound/stream/STRM_CRN64_NOKONOKO_BEACH_F.bcstm"),
    ("/Course/Gsfc_MarioCircuit2.szs", "/Sound/stream/STRM_CRSFC_MARIO_CIRCUIT2_N.bcstm", "/Sound/stream/STRM_CRSFC_MARIO_CIRCUIT2_F.bcstm"),
    ("/Course/Gwii_CoconutMall.szs", "/Sound/stream/STRM_CRWII_COCONUT_SMALL_N.bcstm", "/Sound/stream/STRM_CRWII_COCONUT_SMALL_F.bcstm"),
    ("/Course/Gds_WaluigiPinball.szs", "/Sound/stream/STRM_CRDS_WALUIGI_PINBALL_N.bcstm", "/Sound/stream/STRM_CRDS_WALUIGI_PINBALL_F.bcstm"),
    ("/Course/Gn64_KalimariDesert.szs", "/Sound/stream/STRM_CRN64_KARAKARA_DESERT_N.bcstm", "/Sound/stream/STRM_CRN64_KARAKARA_DESERT_F.bcstm"),
    ("/Course/Gds_DKPass.szs", "/Sound/stream/STRM_CRDS_DK_SNOW_MOUNTAIN_N.bcstm", "/Sound/stream/STRM_CRDS_DK_SNOW_MOUNTAIN_F.bcstm"),
    ("/Course/Ggc_DaisyCruiser.szs", "/Sound/stream/STRM_CRGC_DAISY_CRUISER_N.bcstm", "/Sound/stream/STRM_CRGC_DAISY_CRUISER_F.bcstm"),
    ("/Course/Gwii_MapleTreeway.szs", "/Sound/stream/STRM_CRWII_MAPLE_TREEHOUSE_N.bcstm", "/Sound/stream/STRM_CRWII_MAPLE_TREEHOUSE_F.bcstm"),
    ("/Course/Gwii_KoopaCape.szs", "/Sound/stream/STRM_CRWII_NOKONOKO_CAPE_N.bcstm", "/Sound/stream/STRM_CRWII_NOKONOKO_CAPE_F.bcstm"),
    ("/Course/Ggc_DinoDinoJungle.szs", "/Sound/stream/STRM_CRGC_DINO_DINO_JUNGLE_N.bcstm", "/Sound/stream/STRM_CRGC_DINO_DINO_JUNGLE_F.bcstm"),
    ("/Course/Gds_AirshipFortress.szs", "/Sound/stream/STRM_CRDS_KILLER_SHIP_N.bcstm", "/Sound/stream/STRM_CRDS_KILLER_SHIP_F.bcstm"),
    ("/Course/Gsfc_RainbowRoad.szs", "/Sound/stream/STRM_CRSFC_RAINBOW_ROAD_N.bcstm", "/Sound/stream/STRM_CRSFC_RAINBOW_ROAD_F.bcstm"),
]

_MENU_MUSIC_FILES = {
    "STRM_TITLE.bcstm": "/Sound/stream/STRM_TITLE.bcstm",
    "STRM_MENU_SINGLE_MULTI.bcstm": "/Sound/stream/STRM_MENU_SINGLE_MULTI.bcstm",
    "STRM_MENU_WIFI.bcstm": "/Sound/stream/STRM_MENU_WIFI.bcstm",
    "STRM_STAFF_MOD.bcstm": "/Sound/stream/STRM_STAFF.bcstm",
}


def is_mk7_title(title_id: str | None) -> bool:
    return bool(title_id and title_id.strip().lower() in MK7_TITLE_IDS)


def ctgp7_wup_title_id(title_id: str | None) -> str | None:
    if not title_id:
        return None
    return MK7_TITLE_IDS.get(title_id.strip().lower())


def _normalize_mk7(name: str) -> str:
    return name.upper().replace("_", "").replace("WUHU", "WUFU")


def _index_level3_romfs(path: Path) -> dict[str, tuple[int, int]]:
    """Return {path: (abs_offset, size)} for all files inside a level-3 romfs.bin."""
    with path.open("rb") as f:
        hdr = struct.unpack("<10I", f.read(40))
        if hdr[0] != 40:
            raise ValueError("romfs.bin is not a level-3 RomFS image")
        data_off = hdr[9]
        f.seek(hdr[3])
        dmt = f.read(hdr[4])
        f.seek(hdr[7])
        fmt = f.read(hdr[8])

    files: dict[str, tuple[int, int]] = {}
    missing = 0xFFFFFFFF

    def walk(doff: int, prefix: str) -> None:
        _, _, child, foff, _, nlen = struct.unpack_from("<6I", dmt, doff)
        name = dmt[doff + 24 : doff + 24 + nlen].decode("utf-16-le") if doff else ""
        cur = f"{prefix}/{name}" if name else prefix
        while foff != missing:
            _, next_f, f_off, f_sz, _, fnlen = struct.unpack_from("<IIQQII", fmt, foff)
            fname = fmt[foff + 32 : foff + 32 + fnlen].decode("utf-16-le")
            files[f"{cur}/{fname}"] = (data_off + f_off, f_sz)
            foff = next_f
        c = child
        while c != missing:
            walk(c, cur)
            c = struct.unpack_from("<I", dmt, c + 4)[0]

    walk(0, "")
    return files


def _vanilla_slots_from_romfs(romfs_files: dict[str, tuple[int, int]]) -> list[tuple[str, str, str]]:
    """Resolve the 32 vanilla race courses in official MK7 Cup order (Cup 0..7 x 4)
    along with their exact N/F stream paths."""
    streams: dict[str, dict[str, str]] = {}
    course_ci: dict[str, str] = {}
    for p in romfs_files:
        if p.startswith("/Sound/stream/STRM_") and p.endswith(".bcstm"):
            stem = Path(p).stem
            if stem.startswith("STRM_"):
                stem = stem[5:]
            if stem.endswith(("_N", "_F")):
                streams.setdefault(_normalize_mk7(stem[:-2]), {})[stem[-1]] = p
        elif p.startswith("/Course/") and p.endswith(".szs"):
            course_ci[Path(p).stem.lower()] = p

    slots: list[tuple[str, str, str]] = []
    for vanilla_stem, _ in ctgp7_ui.VANILLA_COURSE_ORDER:
        p = course_ci.get(vanilla_stem.lower())
        if not p:
            continue
        norm = _normalize_mk7(Path(p).stem)
        prefix = next(
            (pr for pr in ("CTR", "AGB", "DS", "GC", "N64", "SFC", "WII") if norm[1:].startswith(pr)),
            None,
        )
        if not prefix:
            continue
        default = "C" + ("N" if prefix == "CTR" else "R" + prefix) + norm[1 + len(prefix) :]
        pair = streams.get(_MK7_MUSIC_ALIASES.get(norm, default), {})
        slots.append((p, pair.get("N", ""), pair.get("F", "")))

    return slots if len(slots) == 32 else list(_FALLBACK_VANILLA_SLOTS)


class _Ctgp7Source:
    """Unified read-only view over a CTGP-7 .zip, .3dsx, or extracted folder."""

    def __init__(self, src: Path):
        self.src = Path(src)
        self.kind = ""
        self._zf: zipfile.ZipFile | None = None
        self._fp = None
        self._romfs_data_base = 0
        # normalized path (relative to data root, e.g. 'gamefs/Course/Foo.szs') -> (offset, size) or Path
        self.entries: dict[str, tuple[int, int] | Path] = {}

    def __enter__(self) -> "_Ctgp7Source":
        self._open()
        return self

    def __exit__(self, *exc) -> None:
        if self._fp is not None:
            try:
                self._fp.close()
            except OSError:
                pass
            self._fp = None
        if self._zf is not None:
            try:
                self._zf.close()
            except OSError:
                pass
            self._zf = None

    @staticmethod
    def _strip_prefix(p: str) -> str:
        p = p.replace("\\", "/").lstrip("/")
        for pref in ("cdn/data/", "CTGP-7/", "ctgp-7/", "data/"):
            if p.startswith(pref):
                p = p[len(pref) :]
        return p

    def _index_3dsx_stream(self, fp) -> None:
        hdr = fp.read(44)
        if len(hdr) < 44 or hdr[:4] != b"3DSX":
            raise ValueError("Invalid 3DSX header in CTGP-7 archive")
        romfs_off = struct.unpack_from("<I", hdr, 40)[0]
        if romfs_off == 0:
            raise ValueError("3DSX has no embedded RomFS")
        fp.seek(romfs_off)
        rh = fp.read(0x28)
        if len(rh) < 0x28:
            raise ValueError("Truncated RomFS header in 3DSX")
        hlen, _, _, dmt_off, dmt_sz, _, _, fmt_off, fmt_sz, fdoff = struct.unpack("<10I", rh)
        if hlen != 0x28:
            raise ValueError("Unsupported RomFS header length in 3DSX")
        self._romfs_data_base = romfs_off + fdoff
        fp.seek(romfs_off + dmt_off)
        dmt = fp.read(dmt_sz)
        fp.seek(romfs_off + fmt_off)
        fmt = fp.read(fmt_sz)

        missing = 0xFFFFFFFF

        def walk(doff: int, prefix: str) -> None:
            _, _, child, foff, _, nlen = struct.unpack_from("<6I", dmt, doff)
            name = dmt[doff + 24 : doff + 24 + nlen].decode("utf-16-le") if doff else ""
            cur = f"{prefix}/{name}" if name else prefix
            while foff != missing:
                _, next_f, data_off, data_sz, _, fnlen = struct.unpack_from("<IIQQII", fmt, foff)
                fname = fmt[foff + 32 : foff + 32 + fnlen].decode("utf-16-le")
                rel = self._strip_prefix(f"{cur}/{fname}")
                self.entries[rel] = (data_off, data_sz)
                foff = next_f
            c = child
            while c != missing:
                walk(c, cur)
                c = struct.unpack_from("<I", dmt, c + 4)[0]

        walk(0, "")

    def _open(self) -> None:
        if not self.src.exists():
            raise FileNotFoundError(f"CTGP-7 source not found: {self.src}")
        if self.src.is_dir():
            self.kind = "dir"
            # Locate the directory containing gamefs/Course
            root = self.src
            for cand in (
                self.src,
                self.src / "CTGP-7",
                self.src / "cdn" / "data",
                self.src / "data",
            ):
                if (cand / "gamefs" / "Course").is_dir():
                    root = cand
                    break
            for dirpath, _, filenames in os.walk(root):
                for fn in filenames:
                    full = Path(dirpath) / fn
                    rel = full.relative_to(root).as_posix()
                    self.entries[self._strip_prefix(rel)] = full
        elif self.src.suffix.lower() == ".zip":
            self.kind = "zip_3dsx"
            self._zf = zipfile.ZipFile(self.src, "r")
            dsx = next((n for n in self._zf.namelist() if n.lower().endswith(".3dsx")), None)
            if not dsx:
                raise ValueError("ZIP does not contain a CTGP-7 .3dsx installer")
            self._fp = self._zf.open(dsx, "r")
            self._index_3dsx_stream(self._fp)
        elif self.src.suffix.lower() == ".3dsx":
            self.kind = "3dsx"
            self._fp = self.src.open("rb")
            self._index_3dsx_stream(self._fp)
        else:
            raise ValueError("Select ctgp-7_cia_offline_installer.zip, CTGP-7_Downloader.3dsx, or a CTGP-7 folder")

    def read_bytes(self, rel: str) -> bytes:
        val = self.entries[rel]
        if isinstance(val, Path):
            return val.read_bytes()
        off, sz = val
        assert self._fp is not None
        self._fp.seek(self._romfs_data_base + off)
        return self._fp.read(sz)

    def copy_to(self, rel: str, dst: Path) -> int:
        dst.parent.mkdir(parents=True, exist_ok=True)
        val = self.entries[rel]
        if isinstance(val, Path):
            shutil.copyfile(val, dst)
            return dst.stat().st_size
        off, sz = val
        assert self._fp is not None
        self._fp.seek(self._romfs_data_base + off)
        rem = sz
        with dst.open("wb") as out:
            while rem > 0:
                chunk = self._fp.read(min(rem, 1 << 20))
                if not chunk:
                    break
                out.write(chunk)
                rem -= len(chunk)
        return sz - rem


def inspect_ctgp7(src_path: str | Path) -> dict:
    """Fast inspection of a CTGP-7 archive or folder for Builder UI validation."""
    try:
        with _Ctgp7Source(Path(src_path)) as src:
            courses = [k for k in src.entries if k.startswith("gamefs/Course/") and k.endswith(".szs")]
            sounds = [k for k in src.entries if k.startswith("gamefs/Sound/stream/") and k.endswith(".bcstm")]
            ui = [k for k in src.entries if k.startswith("gamefs/UI/") and k.endswith(".bclim")]
            karts = [k for k in src.entries if k.startswith("MyStuff/Karts/Kart/") and k.endswith(".bcmdl")]
            chars = [k for k in src.entries if k.startswith("MyStuff/Characters/") and k.endswith(".chpack")]
            if not courses:
                return {"ok": False, "error": "No se encontraron pistas .szs de CTGP-7 en el archivo seleccionado."}
            extra_packs = (len(courses) + 31) // 32
            return {
                "ok": True,
                "kind": src.kind,
                "courses": len(courses),
                "sounds": len(sounds),
                "ui": len(ui),
                "karts": len(karts),
                "characters": len(chars),
                "packs": 1 + extra_packs,
                "summary": f"{len(courses)} pistas · {len(sounds)} músicas · {len(karts)} karts · {len(ui)} UI",
                "error": "",
            }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _parse_music_slots(src: _Ctgp7Source) -> dict[str, str]:
    key = next((k for k in src.entries if k.endswith("resources/musicSlots.ini")), None)
    if not key:
        return {}
    text = src.read_bytes(key).decode("utf-8", errors="replace")
    out: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("::")]
        if len(parts) >= 2 and parts[0] and parts[1]:
            out[parts[0].lower()] = parts[1]
    return out


def extract_ctgp7_pack(
    src_path: str | Path,
    dst_dir: str | Path,
    romfs_bin: str | Path | None = None,
    progress_cb: Callable[[str], None] | None = None,
) -> dict:
    """Extract all usable CTGP-7 assets into dst_dir and generate manifest.txt.

    Preserves 100% of vanilla MK7 tracks as Pack 0, distributes all custom
    courses across Packs 1..N (32 tracks per pack, none discarded), and adds
    independent UI/Music and Custom Karts overlays.
    """
    dst = Path(dst_dir)
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)

    romfs_files: dict[str, tuple[int, int]] | None = None
    romfs_path_obj = Path(romfs_bin) if (romfs_bin and Path(romfs_bin).is_file()) else None
    if romfs_path_obj:
        try:
            romfs_files = _index_level3_romfs(romfs_path_obj)
        except Exception:
            romfs_files = None

    vanilla_slots = _vanilla_slots_from_romfs(romfs_files) if romfs_files else list(_FALLBACK_VANILLA_SLOTS)
    romfs_ci = {p.lower(): p for p in romfs_files} if romfs_files else None

    def resolve_romfs_path(path: str) -> str | None:
        if romfs_ci is None:
            return path
        return romfs_ci.get(path.lower())

    with _Ctgp7Source(Path(src_path)) as src:
        music_map = _parse_music_slots(src)
        raw_courses = sorted(k for k in src.entries if k.startswith("gamefs/Course/") and k.endswith(".szs"))
        if not raw_courses:
            raise ValueError("CTGP-7 archive contains no custom courses")

        course_rel_by_stem = {Path(k).stem.lower(): k for k in raw_courses}

        # Parse official CTGP-7 cups and multilingual names (Lang_ENG + all Lang_*)
        lang_texts: dict[str, dict[str, str]] = {}
        eng_cups: list[tuple[str, str, list[tuple[str, str]]]] = []
        for k in sorted(src.entries):
            if k.startswith("MyStuff/Languages/Lang_") and k.endswith("/Text.txt"):
                lang_key = k.split("/")[2]  # e.g. Lang_SPA
                cups_parsed, id_map = ctgp7_ui.parse_ctgp7_text(src.read_bytes(k).decode("utf-8", errors="replace"))
                lang_texts[lang_key] = id_map
                if lang_key == "Lang_ENG" and cups_parsed:
                    eng_cups = cups_parsed

        # Parse kart localized names (MyStuff/Karts/Lang_*.txt -> MSBT 1107..1304)
        kart_lang_texts: dict[str, dict[int, str]] = {}
        for k in sorted(src.entries):
            if k.startswith("MyStuff/Karts/Lang_") and k.endswith(".txt"):
                lang_key = Path(k).stem  # e.g. Lang_SPA
                kart_lang_texts[lang_key] = ctgp7_ui.parse_kart_lang_text(
                    src.read_bytes(k).decode("utf-8", errors="replace")
                )

        # Build official cup-ordered course list + per-pack MSBT name maps
        # ordered_course_entries: list of (course_rel, cup_id_or_None, track_id_or_None)
        ordered_course_entries: list[tuple[str, str | None, str | None]] = []
        if eng_cups:
            stems = [Path(k).stem for k in raw_courses]
            ordered_cups, leftovers = ctgp7_ui.match_cups_to_courses(eng_cups, stems)
            for cid, ctr_list in ordered_cups:
                for tid, stem in ctr_list:
                    crel = course_rel_by_stem.get(stem.lower())
                    if crel:
                        ordered_course_entries.append((crel, cid, tid))
            for stem in leftovers:
                crel = course_rel_by_stem.get(stem.lower())
                if crel:
                    ordered_course_entries.append((crel, None, None))
        else:
            ordered_course_entries = [(k, None, None) for k in raw_courses]

        sound_lookup: dict[str, str] = {}
        for k in src.entries:
            if k.startswith("gamefs/Sound/stream/") and k.endswith(".bcstm"):
                sound_lookup[Path(k).name.upper()] = k

        ui_files = sorted(k for k in src.entries if k.startswith("gamefs/UI/") and k.endswith(".bclim"))
        kart_files = sorted(k for k in src.entries if k.startswith("MyStuff/Karts/Kart/") and k.endswith(".bcmdl"))

        to_extract: dict[str, str] = {}  # src_rel -> dst_rel
        manifest_lines: list[str] = ["# CTGP-7 Wii U Edition Manifest (Offline + Citra Rooms)"]

        num_custom_packs = (len(ordered_course_entries) + 31) // 32
        total_packs = 1 + num_custom_packs
        manifest_lines.append(f"PACKS {total_packs}")
        manifest_lines.append("PACK_NAME 0 Original MK7 (32)")
        for pidx in range(1, total_packs):
            start = (pidx - 1) * 32
            chunk_len = min(32, len(ordered_course_entries) - start)
            if chunk_len == 32:
                label = f"CTGP-7 Vol. {pidx} (32)"
            else:
                label = f"CTGP-7 Bonus (+{chunk_len})"
            manifest_lines.append(f"PACK_NAME {pidx} {label}")

        # 1) Custom track packs (P1..PN) + paired music streams + per-pack MSBT IDs
        track_overrides = 0
        music_overrides = 0
        pack_msbt_ids: dict[int, dict[int, str]] = {}  # pack_id -> {mk7_msbt_id: ctgp7_id_or_literal}
        for idx, (course_rel, cid, tid) in enumerate(ordered_course_entries):
            pack_id = 1 + (idx // 32)
            slot_idx = idx % 32
            cup_slot = slot_idx // 4
            vanilla_course, vanilla_bgm_n, vanilla_bgm_f = vanilla_slots[slot_idx]

            dst_course = "Course/" + Path(course_rel).name
            to_extract[course_rel] = dst_course
            manifest_lines.append(f"P{pack_id} {vanilla_course} {dst_course}")
            track_overrides += 1

            pmap = pack_msbt_ids.setdefault(pack_id, {})
            if cid and cup_slot < len(ctgp7_ui.CUP_MSBT_IDS):
                pmap[ctgp7_ui.CUP_MSBT_IDS[cup_slot]] = cid
            if slot_idx < len(ctgp7_ui.VANILLA_COURSE_ORDER):
                _, course_msbt_id = ctgp7_ui.VANILLA_COURSE_ORDER[slot_idx]
                if tid:
                    pmap[course_msbt_id] = tid
                else:
                    # Bonus track without Text.txt entry (e.g. Ctgp_CrystalValley -> Crystal Valley)
                    pretty = Path(course_rel).stem
                    if pretty.startswith("Ctgp_"):
                        pretty = pretty[5:]
                    pretty = "".join((" " + ch if ch.isupper() else ch) for ch in pretty).strip()
                    pmap[course_msbt_id] = "LITERAL:" + pretty

            stem = Path(course_rel).stem
            mkey = music_map.get(stem.lower())
            if mkey:
                for suffix, vanilla_bgm in (("N", vanilla_bgm_n), ("F", vanilla_bgm_f)):
                    if not vanilla_bgm:
                        continue
                    cand = next(
                        (
                            sound_lookup[c]
                            for c in (f"STRM_C{mkey}_{suffix}.BCSTM", f"STRM_{mkey}_{suffix}.BCSTM")
                            if c in sound_lookup
                        ),
                        None,
                    )
                    if cand:
                        dst_bgm = "Sound/stream/" + Path(cand).name
                        to_extract[cand] = dst_bgm
                        manifest_lines.append(f"P{pack_id} {vanilla_bgm} {dst_bgm}")
                        music_overrides += 1

        # 1b) Patch native MK7 /UI/common-*.szs MSBT per pack so Cup & Course Select
        # show the real CTGP-7 cup and track names in every language!
        patched_ui_langs = 0
        if lang_texts:
            common_sources: list[tuple[str, str, bytes]] = []  # (romfs_path, lang_key, orig_szs_bytes)
            if romfs_files and romfs_path_obj:
                with romfs_path_obj.open("rb") as rf:
                    for fname, lang_key in ctgp7_ui.COMMON_SZS_TO_LANG.items():
                        rpath = resolve_romfs_path(f"/UI/{fname}")
                        if rpath and rpath in romfs_files:
                            off, sz = romfs_files[rpath]
                            rf.seek(off)
                            common_sources.append((rpath, lang_key, rf.read(sz)))
            else:
                # Standalone fallback (no romfs.bin): use CTGP-7's bundled common-es/ee.szs
                for fname, lang_key in (("common-es.szs", "Lang_SPA"), ("common-ee.szs", "Lang_ENG")):
                    key = f"MyStuff/Languages/{lang_key}/{fname}"
                    if key in src.entries:
                        common_sources.append((f"/UI/{fname}", lang_key, src.read_bytes(key)))

            eng_map = lang_texts.get("Lang_ENG", {})
            eng_karts = kart_lang_texts.get("Lang_ENG", {})
            for pack_id, id_spec in sorted(pack_msbt_ids.items()):
                for romfs_common_path, lang_key, orig_szs in common_sources:
                    lmap = lang_texts.get(lang_key, eng_map)
                    repl: dict[int, str] = {}
                    # Include custom Kart/Tire/Glider localized names
                    for kid, kval in (kart_lang_texts.get(lang_key) or eng_karts).items():
                        repl[kid] = kval
                    for msbt_id, ref in id_spec.items():
                        if ref.startswith("LITERAL:"):
                            repl[msbt_id] = ref[8:]
                        else:
                            val = lmap.get(ref) or eng_map.get(ref)
                            if val:
                                repl[msbt_id] = val
                    if not repl:
                        continue
                    try:
                        patched = ctgp7_ui.patch_common_szs(orig_szs, repl)
                        rel_out = f"UI/P{pack_id}/{Path(romfs_common_path).name}"
                        out_fp = dst / rel_out
                        out_fp.parent.mkdir(parents=True, exist_ok=True)
                        out_fp.write_bytes(patched)
                        manifest_lines.append(f"P{pack_id} {romfs_common_path} {rel_out}")
                        patched_ui_langs += 1
                    except Exception:
                        pass

        # 2) UI & Menu Music overlay (independent toggle)
        ui_overrides = 0
        for ui_rel in ui_files:
            sub = ui_rel[7:] if ui_rel.startswith("gamefs/") else ui_rel
            romfs_target = resolve_romfs_path("/" + sub)
            if romfs_target:
                to_extract[ui_rel] = sub
                manifest_lines.append(f"UI {romfs_target} {sub}")
                ui_overrides += 1

        for fname, vanilla_target in _MENU_MUSIC_FILES.items():
            cand = sound_lookup.get(fname.upper())
            romfs_target = resolve_romfs_path(vanilla_target)
            if cand and romfs_target:
                dst_bgm = "Sound/stream/" + Path(cand).name
                to_extract[cand] = dst_bgm
                manifest_lines.append(f"UI {romfs_target} {dst_bgm}")
                ui_overrides += 1

        # 3) Custom Karts / Tires / Gliders overlay (independent toggle)
        kart_overrides = 0
        for k_rel in kart_files:
            sub = k_rel[14:] if k_rel.startswith("MyStuff/Karts/") else k_rel
            romfs_target = resolve_romfs_path("/" + sub)
            if romfs_target:
                to_extract[k_rel] = sub
                manifest_lines.append(f"KART {romfs_target} {sub}")
                kart_overrides += 1

        # 4) Curated Character Rosters (C1..C3 from .chpack, Roster 0 = Original MK7)
        chpack_by_stem = {
            Path(k).stem.lower(): k
            for k in src.entries
            if k.startswith("MyStuff/Characters/") and k.endswith(".chpack")
        }
        needed_chpacks: dict[str, list[int]] = {}  # src_rel -> list of roster_ids
        roster_names = ["Original MK7"]
        for r_idx, (r_label, char_list) in enumerate(ctgp7_ui.CURATED_CHAR_ROSTERS, 1):
            roster_names.append(r_label)
            for cname in char_list:
                crel = chpack_by_stem.get(cname.lower())
                if crel:
                    needed_chpacks.setdefault(crel, []).append(r_idx)

        char_model_overrides = 0
        if needed_chpacks:
            manifest_lines.append(f"CHAR_PACKS {len(roster_names)}")
            for r_idx, r_label in enumerate(roster_names):
                manifest_lines.append(f"CHAR_PACK_NAME {r_idx} {r_label}")

            # Read .chpack files in ascending RomFS offset order (fast linear streaming!)
            ordered_chpacks = sorted(
                needed_chpacks.items(),
                key=lambda kv: src.entries[kv[0]][0] if isinstance(src.entries[kv[0]], tuple) else 0,
            )
            for crel, r_ids in ordered_chpacks:
                parsed = ctgp7_ui.extract_chpack(src.read_bytes(crel))
                if not parsed or not parsed.get("models"):
                    continue
                oc = parsed["orig_char"]
                cstem = Path(crel).stem
                model_romfs_map = {
                    "driver.bcmdl": f"/Driver/{oc}/{oc}.bcmdl",
                    "driver_lod.bcmdl": f"/Driver/{oc}_lod/{oc}_lod.bcmdl",
                    "driver_menu.bcmdl": f"/Driver/{oc}_menu/{oc}_menu.bcmdl",
                    "emblem.bcmdl": f"/Kart/Emblem/emblem_{oc}/emblem_{oc}.bcmdl",
                    "emblem_lod.bcmdl": f"/Kart/Emblem/emblem_{oc}_lod/emblem_{oc}_lod.bcmdl",
                    "body_std.bcmdl": f"/Kart/Body/body_std/body_std_{oc}.bcmdl",
                    "body_pipe.bcmdl": f"/Kart/Body/body_pipe/body_pipe_{oc}.bcmdl",
                }
                for mkey, blob in parsed["models"].items():
                    target_path = resolve_romfs_path(model_romfs_map[mkey])
                    if not target_path:
                        continue
                    rel_out = f"Chars/{cstem}/{mkey}"
                    out_fp = dst / rel_out
                    out_fp.parent.mkdir(parents=True, exist_ok=True)
                    out_fp.write_bytes(blob)
                    for r_idx in r_ids:
                        manifest_lines.append(f"C{r_idx} {target_path} {rel_out}")
                    char_model_overrides += 1

        # Extract all selected files in ascending RomFS offset order so
        # ZipExtFile streams strictly forward (seconds instead of minutes).
        ordered_items = sorted(
            to_extract.items(),
            key=lambda kv: src.entries[kv[0]][0] if isinstance(src.entries[kv[0]], tuple) else 0,
        )
        total_files = len(ordered_items)
        total_bytes = 0
        for i, (srel, drel) in enumerate(ordered_items, 1):
            if progress_cb and (i == 1 or i % 25 == 0 or i == total_files):
                progress_cb(f"Extrayendo CTGP-7 ({i}/{total_files})...")
            total_bytes += src.copy_to(srel, dst / drel)

        (dst / "manifest.txt").write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")

        # 5) Build Native In-Game CTGP-7 manifest (native_manifest.txt) for MK7 v1.2 hooks
        spa_map = lang_texts.get("Lang_SPA", {})
        eng_map = lang_texts.get("Lang_ENG", {})
        native_lines: list[str] = [
            "# CTGP-7 Native In-Game Manifest (MK7 USA v1.2)",
            "CUP_PAGE 0 Original MK7 (8 Copas)",
            "CUP_NAME 0 0 Champinon",
            "CUP_NAME 0 1 Flor",
            "CUP_NAME 0 2 Estrella",
            "CUP_NAME 0 3 Especial",
            "CUP_NAME 0 4 Caparazon",
            "CUP_NAME 0 5 Platano",
            "CUP_NAME 0 6 Hoja",
            "CUP_NAME 0 7 Centella",
        ]
        for pidx in range(1, total_packs):
            start = (pidx - 1) * 32
            chunk = ordered_course_entries[start : start + 32]
            lbl = f"CTGP-7 Vol. {pidx} (8 Copas)" if len(chunk) == 32 else f"CTGP-7 Bonus (+{len(chunk)} pistas)"
            native_lines.append(f"CUP_PAGE {pidx} {lbl}")
            seen_cups: dict[int, str] = {}
            for slot_idx, (course_rel, cid, _tid) in enumerate(chunk):
                cup_slot = slot_idx // 4
                if cup_slot not in seen_cups:
                    cname = (spa_map.get(cid) or eng_map.get(cid) or f"Copa {cup_slot + 1}") if cid else f"Bonus {cup_slot + 1}"
                    # Keep clean ASCII-safe short cup name for Wii U HUD bar
                    cname = " ".join(cname.split())[:22]
                    seen_cups[cup_slot] = cname
                    native_lines.append(f"CUP_NAME {pidx} {cup_slot} {cname}")
                vanilla_course = vanilla_slots[slot_idx][0]
                v_stem = Path(vanilla_course).stem.lower()
                tbl_idx = _MK7_COURSE_TABLE_INDEX.get(v_stem, slot_idx)
                native_lines.append(f"COURSE {pidx} {tbl_idx} {Path(course_rel).stem}")

        # Character pages: Page 0 = Original 17 untouched, Pages 1..N = ALL CTGP-7 .chpack characters
        all_chpacks = sorted(Path(k).stem.replace("_", " ") for k in chpack_by_stem.values())
        native_lines.append("CHARA_PAGE Original MK7 (17)|Lista original intacta")
        per_page = 16
        for p0 in range(0, len(all_chpacks), per_page):
            pg_chars = all_chpacks[p0 : p0 + per_page]
            pg_num = 1 + (p0 // per_page)
            native_lines.append(f"CHARA_PAGE CTGP-7 Roster {pg_num} ({len(pg_chars)})|{', '.join(pg_chars[:6])}")

        # Kart pages: Page 0 = Original MK7, Page 1 = CTGP-7 Custom Parts
        native_lines.append("KART_PAGE Partes Originales MK7|Chasis, ruedas y alas originales")
        native_lines.append(f"KART_PAGE Partes CTGP-7 ({len(kart_files)})|Chasis, ruedas y alas custom")
        (dst / "native_manifest.txt").write_text("\n".join(native_lines) + "\n", encoding="utf-8")

        # 6) Build exact-size Level-3 RomFS metadata (romfs_meta.bin + ext_files.txt)
        # Every vanilla MK7 file keeps its EXACT original offset & size; every CTGP-7 file
        # is added as a real RomFS entry with its EXACT real st_size (ZERO virtual-size freezes!).
        if romfs_path_obj:
            if progress_cb:
                progress_cb("Generando índice RomFS exacto para CTGP-7...")
            extra_romfs: dict[str, tuple[int, str]] = {}
            # Add all 97 custom courses as /Course/<stem>.szs
            for course_rel, _, _ in ordered_course_entries:
                rel_host = "Course/" + Path(course_rel).name
                fp = dst / rel_host
                if fp.is_file():
                    extra_romfs["/Course/" + Path(course_rel).name] = (fp.stat().st_size, rel_host)
            # Add all extracted CTGP-7 music streams as /Sound/stream/<name>.bcstm
            sound_dir = dst / "Sound" / "stream"
            if sound_dir.is_dir():
                for fp in sound_dir.glob("*.bcstm"):
                    rel_host = "Sound/stream/" + fp.name
                    extra_romfs["/Sound/stream/" + fp.name] = (fp.stat().st_size, rel_host)
            # Replace Title Screen logos & title music with exact real sizes
            for ui_rel in ui_files:
                sub = ui_rel[7:] if ui_rel.startswith("gamefs/") else ui_rel
                romfs_target = resolve_romfs_path("/" + sub)
                fp = dst / sub
                if romfs_target and fp.is_file():
                    extra_romfs[romfs_target] = (fp.stat().st_size, sub)
            for fname, vanilla_target in _MENU_MUSIC_FILES.items():
                romfs_target = resolve_romfs_path(vanilla_target)
                fp = dst / "Sound" / "stream" / fname
                if romfs_target and fp.is_file():
                    extra_romfs[romfs_target] = (fp.stat().st_size, "Sound/stream/" + fname)

            romfs_builder.build_extended_romfs_meta(
                romfs_path_obj,
                extra_romfs,
                dst / "romfs_meta.bin",
                dst / "ext_files.txt",
            )

    return {
        "packs": total_packs,
        "courses": track_overrides,
        "music_streams": music_overrides,
        "ui_files": ui_overrides,
        "ui_lang_packs": patched_ui_langs,
        "kart_files": kart_overrides,
        "char_models": char_model_overrides,
        "extracted_files": total_files,
        "extracted_bytes": total_bytes,
    }
