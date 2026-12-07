"""Pure-Python Yaz0 + SARC + MSBT patcher for Mario Kart 7 CTGP-7 Wii U Edition.

Patches MK7's native ``/UI/common-*.szs`` archives per CTGP-7 pack so the
in-game Cup Select and Course Select screens display the real CTGP-7 cup names
and track names (complete with MK7's retro console glyphs SNES/N64/GBA/GCN/DS/Wii)
in the player's language, making each pack feel like an official MK7 Mega DLC.
"""

from __future__ import annotations

import re
import struct
from difflib import SequenceMatcher

# Hash of Common.msbt inside MK7's /UI/common-*.szs SARC archive
COMMON_MSBT_HASH = 0x1DAA5659

# MK7 MSBT IDs for the 16 vanilla non-Mii playable characters
CHAR_CODE_TO_MSBT_ID: dict[str, int] = {
    "mr": 1000,   # Mario
    "lg": 1001,   # Luigi
    "pc": 1002,   # Peach
    "ys": 1003,   # Yoshi
    "bw": 1004,   # Bowser
    "dk": 1005,   # Donkey Kong
    "td": 1006,   # Toad
    "kt": 1007,   # Koopa Troopa
    "wr": 1008,   # Wario
    "ds": 1009,   # Daisy
    "lk": 1010,   # Lakitu
    "rs": 1011,   # Rosalina
    "wig": 1012,  # Wiggler
    "hq": 1013,   # Honey Queen
    "mtl": 1014,  # Metal Mario
    "sh": 1016,   # Shy Guy
}

# 3 curated full-roster CTGP-7 character packs (Roster 0 = Original MK7 untouched)
CURATED_CHAR_ROSTERS: list[tuple[str, list[str]]] = [
    (
        "CTGP-7 All-Stars (16)",
        [
            "Waluigi", "Dry_Bowser", "Piranha_Plant", "Kamek",
            "Dry_Bones", "Mr._L", "Bowser_Jr", "SM64_Mario",
            "Gold_Mario", "Birdo", "King_Boo", "Nabbit",
            "Luma", "King_Bob_omb", "Petey_Piranha", "Boshi",
        ],
    ),
    (
        "CTGP-7 Retro & Classics",
        [
            "ROB", "Midbus", "Eshop_Bag", "Paratroopa",
            "SM64_Luigi", "BabyMario", "Ice_Mario", "Robo_Mario",
            "Birdo_Black", "Pauline", "E_gadd", "Goomba",
            "Gold_Yoshi",
        ],
    ),
    (
        "CTGP-7 Variants & Fun",
        [
            "Gold_ROB", "Gold_Dry_Bones", "Ice_Luigi", "BabyLuigi",
            "Red_Ninja", "ChainChomp", "Birdo_Green", "King_Boo_LM",
            "Shy_Guy_Black", "Blue_Toad", "Woolly_Yoshi",
        ],
    ),
]


def sarc_hash(name: str, mult: int = 0x65) -> int:
    h = 0
    for c in name.encode("utf-8"):
        h = (h * mult + c) & 0xFFFFFFFF
    return h


def parse_kart_lang_text(text: str) -> dict[int, str]:
    """Parse MyStuff/Karts/Lang_*.txt into {msbt_id: decoded_name}."""
    out: dict[int, str] = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "::" not in s:
            continue
        mid, val = [x.strip() for x in s.split("::", 1)]
        if mid.startswith("$") and mid[1:].isdigit():
            out[int(mid[1:])] = decode_ctgp7_text(val)
    return out


def extract_chpack(chpack_bytes: bytes) -> dict:
    """Parse a CTGP-7 .chpack SARC and extract origChar, localized names, and 3D models."""
    if len(chpack_bytes) < 0x20 or chpack_bytes[:4] != b"SARC":
        return {}
    bom = struct.unpack_from("<H", chpack_bytes, 6)[0]
    end = "<" if bom == 0xFEFF else ">"
    hlen = struct.unpack_from(end + "H", chpack_bytes, 4)[0]
    doff = struct.unpack_from(end + "I", chpack_bytes, 12)[0]
    n_nodes = struct.unpack_from(end + "H", chpack_bytes, hlen + 6)[0]
    mult = struct.unpack_from(end + "I", chpack_bytes, hlen + 8)[0]

    by_hash: dict[int, bytes] = {}
    for i in range(n_nodes):
        h, _, b_off, e_off = struct.unpack_from(end + "IIII", chpack_bytes, hlen + 12 + i * 16)
        by_hash[h] = chpack_bytes[doff + b_off : doff + e_off]

    cfg_blob = by_hash.get(sarc_hash("config.ini", mult))
    if not cfg_blob:
        return {}
    orig_char = ""
    names: dict[str, str] = {}
    for line in cfg_blob.decode("utf-8", errors="replace").splitlines():
        s = line.strip()
        if "::" not in s:
            continue
        parts = [p.strip() for p in s.split("::")]
        if parts[0] == "origChar" and len(parts) >= 2:
            orig_char = parts[1].lower()
        elif parts[0].startswith("name_") and len(parts) >= 2:
            lang_code = parts[0][5:]  # e.g. SPA, ENG
            names["Lang_" + lang_code] = parts[1]

    if not orig_char or orig_char not in CHAR_CODE_TO_MSBT_ID:
        return {}

    models: dict[str, bytes] = {}
    for key in ("driver.bcmdl", "driver_lod.bcmdl", "driver_menu.bcmdl",
                "emblem.bcmdl", "emblem_lod.bcmdl", "body_std.bcmdl", "body_pipe.bcmdl"):
        blob = by_hash.get(sarc_hash(key, mult))
        if blob and blob[:4] == b"CGFX":
            models[key] = blob

    return {"orig_char": orig_char, "names": names, "models": models}


# MK7 MSBT IDs for the 8 vanilla Cups (1500..1507)
CUP_MSBT_IDS = [1500, 1501, 1502, 1503, 1504, 1505, 1506, 1507]

# Exact ordered 32 vanilla MK7 race course slots (Cup 0..7 x 4 tracks) using
# MK7's ACTUAL internal RomFS /Course/*.szs filenames (verified from MK7 v1.2 code.bin)
# mapped to their exact Common.msbt course name IDs.
VANILLA_COURSE_ORDER: list[tuple[str, int]] = [
    # Cup 0: Mushroom Cup (1500)
    ("Gctr_ToadCircuit", 1604),
    ("Gctr_RallyCourse", 1601),       # Daisy Hills
    ("Gctr_MarineRoad", 1602),        # Cheep Cheep Lagoon
    ("Gctr_SandTown", 1605),          # Shy Guy Bazaar
    # Cup 1: Flower Cup (1501)
    ("Gctr_WuhuIsland1", 1606),       # Wuhu Loop
    ("Gctr_MarioCircuit", 1600),      # Mario Circuit
    ("Gctr_MusicPark", 1609),         # Music Park
    ("Gctr_GlideLake", 1603),         # Rock Rock Mountain
    # Cup 2: Star Cup (1502)
    ("Gctr_UnderGround", 1608),       # Piranha Plant Slide
    ("Gctr_WarioShip", 1607),         # Wario Shipyard
    ("Gctr_AdvancedCircuit", 1610),   # Neo Bowser City
    ("Gctr_WuhuIsland2", 1611),       # Maka Wuhu
    # Cup 3: Special Cup (1503)
    ("Gctr_DKJungle", 1612),          # DK Jungle
    ("Gctr_IceSlider", 1613),         # Rosalina's Ice World
    ("Gctr_BowserCastle", 1614),      # Bowser's Castle
    ("Gctr_RainbowRoad", 1615),       # Rainbow Road
    # Cup 4: Shell Cup (1504)
    ("Gn64_LuigiCircuit", 1702),      # N64 Luigi Raceway
    ("Gagb_BowserCastle1", 1701),     # GBA Bowser Castle 1
    ("Gwii_MushroomGorge", 1711),     # Wii Mushroom Gorge
    ("Gds_LuigisMansion", 1704),      # DS Luigi's Mansion
    # Cup 5: Banana Cup (1505)
    ("Gn64_KoopaTroopaBeach", 1714),  # N64 Koopa Troopa Beach
    ("Gsfc_MarioCircuit2", 1700),     # SNES Mario Circuit 2
    ("Gwii_CoconutMall", 1708),       # Wii Coconut Mall
    ("Gds_WaluigiPinball", 1705),     # DS Waluigi Pinball
    # Cup 6: Leaf Cup (1506)
    ("Gn64_KalimariDesert", 1703),    # N64 Kalimari Desert
    ("Gds_DKPass", 1706),             # DS DK Pass
    ("Ggc_DaisyCruiser", 1713),       # GCN Daisy Cruiser
    ("Gwii_MapleTreeway", 1710),      # Wii Maple Treeway
    # Cup 7: Lightning Cup (1507)
    ("Gwii_KoopaCape", 1709),         # Wii Koopa Cape
    ("Ggc_DinoDinoJungle", 1712),     # GCN Dino Dino Jungle
    ("Gds_AirshipFortress", 1707),    # DS Airship Fortress
    ("Gsfc_RainbowRoad", 1715),       # SNES Rainbow Road
]

# Maps MK7 common-XX.szs suffix -> CTGP-7 MyStuff/Languages/Lang_YYY folder
COMMON_SZS_TO_LANG: dict[str, str] = {
    "common-us.szs": "Lang_SPA",
    "common-es.szs": "Lang_SPA",
    "common-ue.szs": "Lang_ENG",
    "common-ee.szs": "Lang_ENG",
    "common-uf.szs": "Lang_FRA",
    "common-ef.szs": "Lang_FRA",
    "common-ed.szs": "Lang_DEU",
    "common-ei.szs": "Lang_ITA",
    "common-ep.szs": "Lang_POR",
    "common-en.szs": "Lang_DUT",
    "common-jp.szs": "Lang_JAP",
    "common-kr.szs": "Lang_KOR",
    "common-er.szs": "Lang_RUS",
}

# Explicit exact mappings for abbreviated CTGP-7 course stems -> Text.txt $710xxx IDs
EXACT_TRACK_IDS: dict[str, str] = {
    "$710059": "Ctgp_N64MarioRaceway",
    "$710045": "Ctgp_SkaiiGarden",
    "$710049": "Ctgp_BowserCastle3",
    "$710053": "Ctgp_FrapeSnow",
    "$710054": "Ctgp_MoooMoooFarm",
    "$710096": "Ctgp_GCNMarioCirc",
    "$710055": "Ctgp_BanshBoardT",
    "$710065": "Ctgp_ChpChpBch",
    "$710064": "Ctgp_DeseHill",
    "$710063": "Ctgp_YoshFalls",
    "$710084": "Ctgp_RMXDP1",
    "$710091": "Ctgp_BigBlueFZero1",
    "$710097": "Ctgp_RainbowRdDX",
    "$710106": "Ctgp_N64ShbLnd",
    "$710112": "Ctgp_GBALksdPrk",
    "$710114": "Ctgp_RMXSFCRbwRd",
    "$710118": "Ctgp_VaLkO",
    "$710119": "Ctgp_CliffCircuit",
    "$710122": "Ctgp_SNESDonutPlains2",
    "$710126": "Ctgp_PaintSwpRC",
    "$710129": "Ctgp_DSRainbowRd",
    "$710130": "Ctgp_CoralCape",
    "$710134": "Ctgp_DarkSanctuary",
    "$710137": "Ctgp_DarkStarCastle",
}


def yaz0_decompress(data: bytes) -> bytes:
    if len(data) < 16 or data[:4] != b"Yaz0":
        raise ValueError("Not a Yaz0 archive")
    out_len = struct.unpack_from(">I", data, 4)[0]
    out = bytearray(out_len)
    src = 16
    dst = 0
    while dst < out_len:
        flags = data[src]
        src += 1
        for bit in range(8):
            if dst >= out_len:
                break
            if flags & (0x80 >> bit):
                out[dst] = data[src]
                dst += 1
                src += 1
            else:
                b1, b2 = data[src], data[src + 1]
                src += 2
                dist = ((b1 & 0x0F) << 8) | b2
                length = (b1 >> 4) + 2
                if length == 2:
                    length = data[src] + 0x12
                    src += 1
                cp = dst - (dist + 1)
                for _ in range(length):
                    out[dst] = out[cp]
                    dst += 1
                    cp += 1
    return bytes(out)


def yaz0_compress_fast(raw: bytes) -> bytes:
    """Fast, 100% spec-compliant literal Yaz0 encoder (zero external deps)."""
    out = bytearray(b"Yaz0")
    out += struct.pack(">III", len(raw), 0, 0)
    n = len(raw)
    i = 0
    while i < n:
        out.append(0xFF)
        chunk = raw[i : i + 8]
        out += chunk
        i += len(chunk)
    return bytes(out)


def decode_ctgp7_text(val: str) -> str:
    """Decode CTGP-7 Text.txt escapes like \\uE022\\uE023 into actual Unicode chars."""
    return re.sub(r"\\u([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), val)


def parse_ctgp7_text(text: str) -> tuple[list[tuple[str, str, list[tuple[str, str]]]], dict[str, str]]:
    """Parse CTGP-7 Text.txt into ordered cups + id->decoded_string map."""
    cups: list[tuple[str, str, list[tuple[str, str]]]] = []
    id_map: dict[str, str] = {}
    cur = None
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "::" not in s:
            continue
        mid, val = [x.strip() for x in s.split("::", 1)]
        dec = decode_ctgp7_text(val)
        id_map[mid] = dec
        if mid.startswith("$7000"):
            cur = (mid, dec, [])
            cups.append(cur)
        elif mid.startswith("$710") and cur is not None:
            cur[2].append((mid, dec))
    return cups, id_map


def match_cups_to_courses(
    eng_cups: list[tuple[str, str, list[tuple[str, str]]]],
    course_stems: list[str],
) -> tuple[list[tuple[str, list[tuple[str, str]]]], list[str]]:
    """Map the 24 official CTGP-7 cups to exact .szs course stems.

    Returns:
        - list of (cup_id, [(track_id, course_stem), ...]) in official cup order
        - list of leftover bonus course stems (e.g. Ctgp_CrystalValley)
    """
    stem_ci = {s.lower(): s for s in course_stems}
    used: set[str] = set()
    assigned: dict[str, str] = {}

    def _norm(s: str) -> str:
        s = re.sub(r"^(Ctgp_|Gagb_|Gcn_|Gds_|Ggba_|Ggcn_|Gn64_|Gsfc_|Gwii_)", "", s)
        return re.sub(r"[^a-z0-9]", "", s.lower())

    # Pass 1: explicit exact mappings
    for tid, stem in EXACT_TRACK_IDS.items():
        real = stem_ci.get(stem.lower())
        if real:
            assigned[tid] = real
            used.add(real)

    # Pass 2: global best-pair fuzzy matching for remaining tracks
    remaining_tracks: list[tuple[str, str]] = []
    for _, _, tracks in eng_cups:
        for tid, eng_name in tracks:
            if tid not in assigned:
                clean = re.sub(r"[\uE000-\uF8FF]", "", eng_name).strip()
                remaining_tracks.append((tid, clean))

    remaining_stems = [s for s in course_stems if s not in used]
    pairs: list[tuple[float, str, str]] = []
    for tid, clean in remaining_tracks:
        nt = _norm(clean)
        for st in remaining_stems:
            pairs.append((SequenceMatcher(None, nt, _norm(st)).ratio(), tid, st))
    pairs.sort(key=lambda x: x[0], reverse=True)

    for _, tid, st in pairs:
        if tid in assigned or st in used:
            continue
        assigned[tid] = st
        used.add(st)

    ordered_cups: list[tuple[str, list[tuple[str, str]]]] = []
    for cid, _, tracks in eng_cups:
        ct: list[tuple[str, str]] = []
        for tid, _ in tracks:
            if tid in assigned:
                ct.append((tid, assigned[tid]))
        ordered_cups.append((cid, ct))

    leftovers = sorted(s for s in course_stems if s not in used)
    return ordered_cups, leftovers


def patch_msbt_entries(blob: bytes, replacements: dict[int, str]) -> bytes:
    """Replace selected NLI1 message IDs in a little-endian MsgStdBn (MSBT) blob."""
    if len(blob) < 0x20 or blob[:8] != b"MsgStdBn":
        raise ValueError("Invalid MSBT header")
    bom = struct.unpack_from("<H", blob, 8)[0]
    if bom != 0xFEFF:
        raise ValueError("Expected little-endian MSBT")

    n_sections = struct.unpack_from("<H", blob, 14)[0]
    pos = 0x20
    sections: list[tuple[bytes, bytes]] = []
    nli: dict[int, int] = {}

    for _ in range(n_sections):
        tag = blob[pos : pos + 4]
        sz = struct.unpack_from("<I", blob, pos + 4)[0]
        body = blob[pos + 16 : pos + 16 + sz]
        sections.append((tag, body))
        if tag == b"NLI1":
            cnt = struct.unpack_from("<I", body, 0)[0]
            for i in range(cnt):
                mid, tidx = struct.unpack_from("<II", body, 4 + i * 8)
                nli[tidx] = mid
        pos += 16 + ((sz + 15) & ~15)

    out = bytearray(blob[:0x20])
    for tag, body in sections:
        if tag == b"TXT2":
            cnt = struct.unpack_from("<I", body, 0)[0]
            offs = [struct.unpack_from("<I", body, 4 + i * 4)[0] for i in range(cnt)]
            raw_entries: list[bytes] = []
            for i in range(cnt):
                s = offs[i]
                e = offs[i + 1] if i + 1 < cnt else len(body)
                mid = nli.get(i)
                if mid in replacements:
                    raw_entries.append((replacements[mid] + "\x00").encode("utf-16-le"))
                else:
                    raw_entries.append(body[s:e])

            new_body = bytearray()
            new_body += struct.pack("<I", cnt)
            cur_off = 4 + cnt * 4
            for ent in raw_entries:
                new_body += struct.pack("<I", cur_off)
                cur_off += len(ent)
            for ent in raw_entries:
                new_body += ent
            body = bytes(new_body)

        out += tag
        out += struct.pack("<III", len(body), 0, 0)
        out += body
        pad = (-len(body)) & 15
        if pad:
            out += b"\xAB" * pad

    struct.pack_into("<I", out, 0x12, len(out))
    return bytes(out)


def patch_common_szs(szs_bytes: bytes, replacements: dict[int, str]) -> bytes:
    """Decompress Yaz0, patch Common.msbt (0x1daa5659) inside SARC, and re-pack."""
    raw = yaz0_decompress(szs_bytes)
    if raw[:4] != b"SARC":
        raise ValueError("common-*.szs is not a SARC archive")
    bom = struct.unpack_from("<H", raw, 6)[0]
    end = "<" if bom == 0xFEFF else ">"
    hlen = struct.unpack_from(end + "H", raw, 4)[0]
    doff = struct.unpack_from(end + "I", raw, 12)[0]
    n_nodes = struct.unpack_from(end + "H", raw, hlen + 6)[0]

    # Preserve SARC header + SFAT + SFNT up to data offset verbatim, then rebuild
    # node data blocks with 128-byte alignment (safe for CFNT, BCLIM, and MSBT).
    header_prefix = bytearray(raw[:doff])
    data_buf = bytearray()
    for i in range(n_nodes):
        ent_off = hlen + 12 + i * 16
        h, attrs, b_off, e_off = struct.unpack_from(end + "IIII", raw, ent_off)
        blob = raw[doff + b_off : doff + e_off]
        if h == COMMON_MSBT_HASH and blob[:8] == b"MsgStdBn":
            blob = patch_msbt_entries(blob, replacements)
        align = 128
        pad = (-len(data_buf)) & (align - 1)
        if pad:
            data_buf += b"\x00" * pad
        new_b = len(data_buf)
        data_buf += blob
        new_e = len(data_buf)
        struct.pack_into(end + "IIII", header_prefix, ent_off, h, attrs, new_b, new_e)

    rebuilt = bytes(header_prefix) + bytes(data_buf)
    rebuilt_arr = bytearray(rebuilt)
    struct.pack_into(end + "I", rebuilt_arr, 8, len(rebuilt_arr))
    return yaz0_compress_fast(bytes(rebuilt_arr))
