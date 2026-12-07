#pragma once

#include <algorithm>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <map>
#include <string>
#include <vector>

namespace wiiu::ctgp7 {

enum class SlotKind : uint8_t {
    Pack = 0,   // P1..PN (tracks, track music, common-*.szs)
    Chars = 1,  // C1..CM (character .bcmdl models)
    Kart = 2,   // KART (custom kart/tire/wing models)
    Ui = 3,     // UI (title screen .bclim & menu music)
};

struct LiveSlot {
    std::string romfs_path;
    // Per-pack host paths (index 0 = nullptr -> vanilla romfs.bin)
    std::vector<std::string> pack_hosts;
    std::vector<std::string> char_hosts;
    std::string kart_host;
    std::string ui_host;
};

struct State {
    bool loaded = false;
    bool present = false;
    std::string root_dir;
    std::string cfg_path;

    int pack_count = 0;
    std::vector<std::string> pack_names;
    int char_pack_count = 0;
    std::vector<std::string> char_pack_names;

    // Unified live slot table (indexed by slot_id in fs.cpp)
    std::vector<LiveSlot> slots;
    std::map<std::string, int> slot_index;

    // Live atomic settings (take effect immediately on next asset load, zero reboot!)
    // Defaults: 100% additive — original MK7 tracks, characters & karts untouched at boot!
    std::atomic<int> active_pack{0};
    std::atomic<int> active_chars{0};
    std::atomic<bool> active_ui{true};
    std::atomic<bool> active_karts{false};
    std::atomic<int> speed_mode{0};  // 0=Normal(1.0x), 1=200cc(1.33x), 2=Ultra(1.50x)
    std::atomic<uint32_t> generation{1};  // bumped on any live switch so fs.cpp flushes fd cache
};

inline State &state() {
    static State s;
    return s;
}

inline int ensure_slot(State &s, const std::string &romfs_path) {
    auto it = s.slot_index.find(romfs_path);
    if (it != s.slot_index.end()) return it->second;
    int id = (int)s.slots.size();
    LiveSlot sl;
    sl.romfs_path = romfs_path;
    sl.pack_hosts.assign(std::max(1, s.pack_count), "");
    sl.char_hosts.assign(std::max(1, s.char_pack_count), "");
    s.slots.push_back(std::move(sl));
    s.slot_index[romfs_path] = id;
    return id;
}

inline void load_config(State &s) {
    // Pure additive defaults: Original MK7 tracks (0), Original characters (0),
    // Original karts (0), CTGP-7 title UI (1), Normal speed (0).
    int p = 0;
    int ch = 0;
    int ui = 1;
    int karts = 0;
    int spd = 0;
    if (!s.cfg_path.empty()) {
        if (FILE *f = std::fopen(s.cfg_path.c_str(), "rb")) {
            char line[128];
            while (std::fgets(line, sizeof line, f)) {
                int v = 0;
                if (std::sscanf(line, "pack=%d", &v) == 1) p = v;
                else if (std::sscanf(line, "chars=%d", &v) == 1) ch = v;
                else if (std::sscanf(line, "ui=%d", &v) == 1) ui = v ? 1 : 0;
                else if (std::sscanf(line, "karts=%d", &v) == 1) karts = v ? 1 : 0;
                else if (std::sscanf(line, "speed=%d", &v) == 1) spd = v;
            }
            std::fclose(f);
        }
    }
    if (s.pack_count > 0) p = std::clamp(p, 0, s.pack_count - 1);
    else p = 0;
    if (s.char_pack_count > 0) ch = std::clamp(ch, 0, s.char_pack_count - 1);
    else ch = 0;
    spd = std::clamp(spd, 0, 2);

    s.active_pack.store(p, std::memory_order_relaxed);
    s.active_chars.store(ch, std::memory_order_relaxed);
    s.active_ui.store(ui != 0, std::memory_order_relaxed);
    s.active_karts.store(karts != 0, std::memory_order_relaxed);
    s.speed_mode.store(spd, std::memory_order_relaxed);
}

inline bool save_config() {
    State &s = state();
    if (!s.present || s.cfg_path.empty()) return false;
    std::error_code ec;
    std::filesystem::create_directories(std::filesystem::path(s.cfg_path).parent_path(), ec);
    FILE *f = std::fopen(s.cfg_path.c_str(), "wb");
    if (!f) return false;
    std::fprintf(f, "pack=%d\nchars=%d\nui=%d\nkarts=%d\nspeed=%d\n",
                 s.active_pack.load(std::memory_order_relaxed),
                 s.active_chars.load(std::memory_order_relaxed),
                 s.active_ui.load(std::memory_order_relaxed) ? 1 : 0,
                 s.active_karts.load(std::memory_order_relaxed) ? 1 : 0,
                 s.speed_mode.load(std::memory_order_relaxed));
    std::fclose(f);
    return true;
}

inline bool init(const std::string &content_dir, const std::string &save_dir) {
    State &s = state();
    if (s.loaded) return s.present;
    s.loaded = true;
    s.root_dir = content_dir + "/ctgp7";
    s.cfg_path = save_dir.empty() ? std::string() : (save_dir + "/ctgp7.cfg");

    const std::string manifest_path = s.root_dir + "/manifest.txt";
    FILE *f = std::fopen(manifest_path.c_str(), "rb");
    if (!f) {
        s.present = false;
        return false;
    }

    char line[512];
    while (std::fgets(line, sizeof line, f)) {
        size_t len = std::strlen(line);
        while (len > 0 && (line[len - 1] == '\n' || line[len - 1] == '\r')) line[--len] = '\0';
        if (len == 0 || line[0] == '#') continue;

        if (std::strncmp(line, "PACKS ", 6) == 0) {
            int n = std::atoi(line + 6);
            if (n > 0 && n <= 16) {
                s.pack_count = n;
                s.pack_names.assign(n, "");
            }
            continue;
        }
        if (std::strncmp(line, "PACK_NAME ", 10) == 0) {
            char *p = line + 10;
            int idx = std::atoi(p);
            const char *sp = std::strchr(p, ' ');
            if (sp && idx >= 0 && idx < s.pack_count) s.pack_names[idx] = std::string(sp + 1);
            continue;
        }
        if (std::strncmp(line, "CHAR_PACKS ", 11) == 0) {
            int n = std::atoi(line + 11);
            if (n > 0 && n <= 16) {
                s.char_pack_count = n;
                s.char_pack_names.assign(n, "");
            }
            continue;
        }
        if (std::strncmp(line, "CHAR_PACK_NAME ", 15) == 0) {
            char *p = line + 15;
            int idx = std::atoi(p);
            const char *sp = std::strchr(p, ' ');
            if (sp && idx >= 0 && idx < s.char_pack_count) s.char_pack_names[idx] = std::string(sp + 1);
            continue;
        }

        const char *sp1 = std::strchr(line, ' ');
        if (!sp1) continue;
        const char *sp2 = std::strchr(sp1 + 1, ' ');
        if (!sp2) continue;

        std::string tag(line, sp1 - line);
        std::string romfs_path(sp1 + 1, sp2 - (sp1 + 1));
        std::string rel_host(sp2 + 1);
        if (romfs_path.empty() || rel_host.empty()) continue;

        const std::string full_host = s.root_dir + "/" + rel_host;
        const int sid = ensure_slot(s, romfs_path);
        LiveSlot &sl = s.slots[sid];

        if (tag == "UI") {
            sl.ui_host = full_host;
        } else if (tag == "KART") {
            sl.kart_host = full_host;
        } else if (tag.size() >= 2 && tag[0] == 'P') {
            int idx = std::atoi(tag.c_str() + 1);
            if (idx >= 0 && idx < s.pack_count) {
                if ((int)sl.pack_hosts.size() <= idx) sl.pack_hosts.resize(s.pack_count);
                sl.pack_hosts[idx] = full_host;
            }
        } else if (tag.size() >= 2 && tag[0] == 'C') {
            int idx = std::atoi(tag.c_str() + 1);
            if (idx >= 0 && idx < s.char_pack_count) {
                if ((int)sl.char_hosts.size() <= idx) sl.char_hosts.resize(s.char_pack_count);
                sl.char_hosts[idx] = full_host;
            }
        }
    }
    std::fclose(f);

    if (s.pack_count <= 0) {
        s.present = false;
        return false;
    }
    for (int i = 0; i < s.pack_count; i++) {
        if (s.pack_names[i].empty())
            s.pack_names[i] = (i == 0) ? "Original MK7 (32)" : ("CTGP-7 Vol. " + std::to_string(i));
    }
    for (int i = 0; i < s.char_pack_count; i++) {
        if (s.char_pack_names[i].empty())
            s.char_pack_names[i] = (i == 0) ? "Original MK7" : ("CTGP-7 Roster " + std::to_string(i));
    }

    load_config(s);
    s.present = true;
    return true;
}

inline bool available() { return state().present; }
inline int pack_count() { return state().pack_count; }
inline int pack_index() { return state().active_pack.load(std::memory_order_relaxed); }
inline int char_pack_count() { return state().char_pack_count; }
inline int char_pack_index() { return state().active_chars.load(std::memory_order_relaxed); }
inline bool ui_enabled() { return state().active_ui.load(std::memory_order_relaxed); }
inline bool karts_enabled() { return state().active_karts.load(std::memory_order_relaxed); }
inline int speed_mode() { return state().speed_mode.load(std::memory_order_relaxed); }
inline uint32_t generation() { return state().generation.load(std::memory_order_acquire); }

inline const std::vector<LiveSlot> &slots() { return state().slots; }

// Returns the active host file path for slot_id right now, or nullptr to read vanilla romfs.bin!
inline const std::string *resolve_live_slot(int slot_id) {
    const State &s = state();
    if (!s.present || slot_id < 0 || slot_id >= (int)s.slots.size()) return nullptr;
    const LiveSlot &sl = s.slots[slot_id];

    const int p = s.active_pack.load(std::memory_order_relaxed);
    if (p > 0 && p < (int)sl.pack_hosts.size() && !sl.pack_hosts[p].empty())
        return &sl.pack_hosts[p];

    const int ch = s.active_chars.load(std::memory_order_relaxed);
    if (ch > 0 && ch < (int)sl.char_hosts.size() && !sl.char_hosts[ch].empty())
        return &sl.char_hosts[ch];

    if (s.active_karts.load(std::memory_order_relaxed) && !sl.kart_host.empty())
        return &sl.kart_host;

    if (s.active_ui.load(std::memory_order_relaxed) && !sl.ui_host.empty())
        return &sl.ui_host;

    return nullptr;
}

inline void cycle_pack(int dir) {
    State &s = state();
    if (!s.present || s.pack_count <= 1) return;
    int cur = s.active_pack.load(std::memory_order_relaxed);
    cur = (cur + dir + s.pack_count) % s.pack_count;
    s.active_pack.store(cur, std::memory_order_relaxed);
    s.generation.fetch_add(1, std::memory_order_release);
    save_config();
}

inline void cycle_chars(int dir) {
    State &s = state();
    if (!s.present || s.char_pack_count <= 1) return;
    int cur = s.active_chars.load(std::memory_order_relaxed);
    cur = (cur + dir + s.char_pack_count) % s.char_pack_count;
    s.active_chars.store(cur, std::memory_order_relaxed);
    s.generation.fetch_add(1, std::memory_order_release);
    save_config();
}

inline void toggle_ui() {
    State &s = state();
    s.active_ui.store(!s.active_ui.load(std::memory_order_relaxed), std::memory_order_relaxed);
    s.generation.fetch_add(1, std::memory_order_release);
    save_config();
}

inline void toggle_karts() {
    State &s = state();
    s.active_karts.store(!s.active_karts.load(std::memory_order_relaxed), std::memory_order_relaxed);
    s.generation.fetch_add(1, std::memory_order_release);
    save_config();
}

// Module 4: Real 200cc kart physics multiplier in MK7 USA v1.2 guest RAM!
// Verified table at 0x005F4AD0: [50cc=0.8f, 100cc=0.9f, 150cc=1.0f]
inline bool apply_200cc_physics(uint8_t *guest_mem, size_t guest_mem_size) {
    constexpr uint32_t kCcTableAddr = 0x005F4AD0u;
    if (!guest_mem || guest_mem_size < kCcTableAddr + 12) return false;
    // Little-endian IEEE-754 float bits: 0.8f = 0x3F4CCCCD, 0.9f = 0x3F666666
    auto rd_le32 = [&](uint32_t a) -> uint32_t {
        return (uint32_t)guest_mem[a] | ((uint32_t)guest_mem[a + 1] << 8) |
               ((uint32_t)guest_mem[a + 2] << 16) | ((uint32_t)guest_mem[a + 3] << 24);
    };
    auto wr_le32 = [&](uint32_t a, uint32_t v) {
        guest_mem[a] = (uint8_t)(v & 0xFF);
        guest_mem[a + 1] = (uint8_t)((v >> 8) & 0xFF);
        guest_mem[a + 2] = (uint8_t)((v >> 16) & 0xFF);
        guest_mem[a + 3] = (uint8_t)((v >> 24) & 0xFF);
    };
    if (rd_le32(kCcTableAddr) != 0x3F4CCCCDu || rd_le32(kCcTableAddr + 4) != 0x3F666666u)
        return false;  // safety guard: only touch if exact MK7 CC table is present
    const int mode = state().speed_mode.load(std::memory_order_relaxed);
    // 0: 1.00f (150cc), 1: 1.33f (200cc real physics!), 2: 1.50f (250cc Ultra!)
    static constexpr uint32_t kMultBits[3] = {0x3F800000u, 0x3FAA3D71u, 0x3FC00000u};
    wr_le32(kCcTableAddr + 8, kMultBits[std::clamp(mode, 0, 2)]);
    return true;
}

inline int cycle_speed_mode(int dir, uint8_t *guest_mem = nullptr, size_t guest_mem_size = 0) {
    State &s = state();
    int cur = s.speed_mode.load(std::memory_order_relaxed);
    cur = (cur + dir + 3) % 3;
    s.speed_mode.store(cur, std::memory_order_relaxed);
    save_config();
    if (guest_mem) apply_200cc_physics(guest_mem, guest_mem_size);
    return cur;
}

inline const char *speed_label(int mode, bool /*es*/) {
    switch (mode) {
    case 1: return "200cc Real (150cc->1.33x)";
    case 2: return "250cc Ultra (150cc->1.50x)";
    default: return "Normal (50/100/150cc)";
    }
}

inline const char *pack_label(int idx) {
    const State &s = state();
    if (idx < 0 || idx >= (int)s.pack_names.size()) return "Original MK7 (32)";
    return s.pack_names[idx].c_str();
}

inline const char *char_pack_label(int idx) {
    const State &s = state();
    if (idx < 0 || idx >= (int)s.char_pack_names.size()) return "Original MK7";
    return s.char_pack_names[idx].c_str();
}

}  // namespace wiiu::ctgp7
