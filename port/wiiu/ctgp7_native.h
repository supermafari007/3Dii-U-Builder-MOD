#pragma once

#include <algorithm>
#include <array>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>

#include "rt.h"
#include "loader.h"

namespace wiiu::ctgp7_native {

enum class Screen : int {
    None = 0,
    ClassSelect = 1,
    CupSelect = 2,
    CharaSelect = 3,
    KartSelect = 4,
};

struct CupPage {
    std::string title;
    std::array<std::string, 8> cup_names;
    std::array<std::string, 32> course_ids;  // RomFS filenames without .szs (for 0x00678D88)
};

struct SimplePage {
    std::string title;
    std::string subtitle;
};

struct State {
    bool initialized = false;
    bool present = false;
    bool hooks_installed = false;
    u32 cc_table_va = 0;      // Dynamically located [0.8f, 0.9f, 1.0f] in .rodata
    u32 course_table_va = 0;  // Dynamically located sead::SafeString[32] CourseNameTable in .data/.bss
    u32 course_pool_va = 0;   // Safe guest RAM pool for 32 x 32-byte course name strings

    std::atomic<int> screen{(int)Screen::None};
    std::atomic<bool> mode_200cc{false};
    std::atomic<int> cup_page{0};
    std::atomic<int> chara_page{0};
    std::atomic<int> kart_page{0};

    std::vector<CupPage> cup_pages;
    std::vector<SimplePage> chara_pages;
    std::vector<SimplePage> kart_pages;

    // Saved original 32 char* pointers from 0x00678D88 + i*8 + 4
    bool saved_vanilla_courses = false;
    std::array<u32, 32> vanilla_course_ptrs{};
};

inline State &st() {
    static State s;
    return s;
}

inline bool available() { return st().present; }
inline Screen active_screen() { return (Screen)st().screen.load(std::memory_order_relaxed); }
inline bool is_200cc() { return st().mode_200cc.load(std::memory_order_relaxed); }
inline int cup_page() { return st().cup_page.load(std::memory_order_relaxed); }
inline int cup_page_count() { return (int)st().cup_pages.size(); }
inline int chara_page() { return st().chara_page.load(std::memory_order_relaxed); }
inline int chara_page_count() { return (int)st().chara_pages.size(); }
inline int kart_page() { return st().kart_page.load(std::memory_order_relaxed); }
inline int kart_page_count() { return (int)st().kart_pages.size(); }

inline u32 rd_le32(u32 va) {
    u8 *p = gptr(va);
    return (u32)p[0] | ((u32)p[1] << 8) | ((u32)p[2] << 16) | ((u32)p[3] << 24);
}

inline void wr_le32(u32 va, u32 v) {
    u8 *p = gptr(va);
    p[0] = (u8)(v & 0xFF);
    p[1] = (u8)((v >> 8) & 0xFF);
    p[2] = (u8)((v >> 16) & 0xFF);
    p[3] = (u8)((v >> 24) & 0xFF);
}

// Locate MK7 CC speed multiplier table [0.8f, 0.9f, 1.0f] in .rodata across v1.0/v1.1/v1.2 & regions
inline u32 find_cc_table() {
    State &s = st();
    if (s.cc_table_va) return s.cc_table_va;
    const u32 lo = g_game.ro_addr;
    const u32 hi = g_game.ro_addr + g_game.ro_size;
    if (!lo || hi <= lo + 12u) return 0;
    for (u32 va = lo; va + 12u <= hi; va += 4u) {
        if (rd_le32(va) == 0x3F4CCCCDu && rd_le32(va + 4u) == 0x3F666666u) {
            const u32 w2 = rd_le32(va + 8u);
            if (w2 == 0x3F800000u || w2 == 0x3FAA3D71u) {
                s.cc_table_va = va;
                return va;
            }
        }
    }
    return 0;
}

// Locate MK7 writable CourseNameTable (sead::SafeString[32+]) in .data/.bss at runtime
inline u32 find_course_table() {
    State &s = st();
    if (s.course_table_va) return s.course_table_va;
    const u32 ro_lo = g_game.ro_addr;
    const u32 ro_hi = g_game.ro_addr + g_game.ro_size;
    const u32 d_lo = g_game.data_addr;
    const u32 d_hi = g_game.data_addr + g_game.data_size + g_game.bss_size;
    if (!ro_lo || !d_lo || d_hi <= d_lo + 256u) return 0;
    for (u32 va = d_lo; va + 256u <= d_hi; va += 4u) {
        const u32 vt0 = rd_le32(va);
        const u32 sp0 = rd_le32(va + 4u);
        if (vt0 < ro_lo || vt0 >= ro_hi || sp0 < ro_lo || sp0 + 16u >= ro_hi) continue;
        if (rd_le32(va + 8u) != vt0) continue;
        const u32 sp1 = rd_le32(va + 12u);
        if (sp1 < ro_lo || sp1 + 16u >= ro_hi) continue;
        const char *c0 = (const char *)gptr(sp0);
        const char *c1 = (const char *)gptr(sp1);
        if (std::strncmp(c0, "Gctr_MarioCircuit", 17) == 0 &&
            std::strncmp(c1, "Gctr_", 5) == 0) {
            s.course_table_va = va;
            return va;
        }
    }
    return 0;
}

// Phase 1: Real 200cc kart physics at MK7 CC table [0.8f, 0.9f, 1.0f]
inline void apply_cc_physics(bool enable_200cc) {
    const u32 cc_va = find_cc_table();
    if (!cc_va) return;
    // 1.00f = 0x3F800000, 1.33f (real 200cc) = 0x3FAA3D71
    wr_le32(cc_va + 8u, enable_200cc ? 0x3FAA3D71u : 0x3F800000u);
}

// Phase 2: Apply active Cup Page to MK7's writable CourseNameTable
inline void apply_cup_page() {
    State &s = st();
    if (!s.present || s.cup_pages.empty()) return;
    const u32 kCourseTable = find_course_table();
    if (!kCourseTable) return;

    if (!s.saved_vanilla_courses) {
        for (int i = 0; i < 32; ++i)
            s.vanilla_course_ptrs[i] = rd_le32(kCourseTable + (u32)i * 8u + 4u);
        s.saved_vanilla_courses = true;
    }

    const int pg = std::clamp(s.cup_page.load(std::memory_order_relaxed), 0, (int)s.cup_pages.size() - 1);
    if (pg == 0) {
        for (int i = 0; i < 32; ++i)
            wr_le32(kCourseTable + (u32)i * 8u + 4u, s.vanilla_course_ptrs[i]);
        return;
    }

    if (s.course_pool_va == 0) {
        u32 bss_end = g_game.data_addr + g_game.data_size + g_game.bss_size;
        s.course_pool_va = (bss_end + 0x10FFFu) & ~0xFFFu;  // 64 KB past .bss
    }

    const CupPage &cp = s.cup_pages[pg];
    for (int i = 0; i < 32; ++i) {
        if (cp.course_ids[i].empty()) {
            wr_le32(kCourseTable + (u32)i * 8u + 4u, s.vanilla_course_ptrs[i]);
            continue;
        }
        const u32 slot_va = s.course_pool_va + (u32)i * 32u;
        char *dst = (char *)gptr(slot_va);
        std::memset(dst, 0, 32);
        std::strncpy(dst, cp.course_ids[i].c_str(), 31);
        wr_le32(kCourseTable + (u32)i * 8u + 4u, slot_va);
    }
}

inline void toggle_200cc() {
    State &s = st();
    bool nxt = !s.mode_200cc.load(std::memory_order_relaxed);
    s.mode_200cc.store(nxt, std::memory_order_relaxed);
    apply_cc_physics(nxt);
}

inline void cycle_cup_page(int dir) {
    State &s = st();
    int n = (int)s.cup_pages.size();
    if (n <= 1) return;
    int cur = s.cup_page.load(std::memory_order_relaxed);
    cur = (cur + dir + n) % n;
    s.cup_page.store(cur, std::memory_order_relaxed);
    apply_cup_page();
}

inline void cycle_chara_page(int dir) {
    State &s = st();
    int n = (int)s.chara_pages.size();
    if (n <= 1) return;
    int cur = s.chara_page.load(std::memory_order_relaxed);
    cur = (cur + dir + n) % n;
    s.chara_page.store(cur, std::memory_order_relaxed);
}

inline void cycle_kart_page(int dir) {
    State &s = st();
    int n = (int)s.kart_pages.size();
    if (n <= 1) return;
    int cur = s.kart_page.load(std::memory_order_relaxed);
    cur = (cur + dir + n) % n;
    s.kart_page.store(cur, std::memory_order_relaxed);
}

// --- MK7 USA v1.2 vtable dispatch hooks ---
inline void hook_class_enter(CPU *) {
    st().screen.store((int)Screen::ClassSelect, std::memory_order_relaxed);
    apply_cc_physics(st().mode_200cc.load(std::memory_order_relaxed));
}

inline void hook_class_decide(CPU *c) {
    // r1 = button index: 0=50cc, 1=100cc, 2=150cc, 3=Mirror
    const u32 btn = c->r[1];
    if (btn == 2 && st().mode_200cc.load(std::memory_order_relaxed)) {
        apply_cc_physics(true);
    } else {
        apply_cc_physics(false);
    }
    st().screen.store((int)Screen::None, std::memory_order_relaxed);
}

inline void hook_cup_enter(CPU *) {
    st().screen.store((int)Screen::CupSelect, std::memory_order_relaxed);
    apply_cup_page();
}

inline void hook_cup_decide(CPU *) {
    apply_cup_page();
    st().screen.store((int)Screen::None, std::memory_order_relaxed);
}

inline void hook_chara_enter(CPU *) {
    st().screen.store((int)Screen::CharaSelect, std::memory_order_relaxed);
}

inline void hook_chara_decide(CPU *) {
    st().screen.store((int)Screen::None, std::memory_order_relaxed);
}

inline void hook_kart_enter(CPU *) {
    st().screen.store((int)Screen::KartSelect, std::memory_order_relaxed);
}

inline void hook_kart_decide(CPU *) {
    st().screen.store((int)Screen::None, std::memory_order_relaxed);
}

inline void hook_clear_screen(CPU *) {
    st().screen.store((int)Screen::None, std::memory_order_relaxed);
}

inline bool init(const std::string &content_dir) {
    State &s = st();
    if (s.initialized) return s.present;
    s.initialized = true;

    const std::string path = content_dir + "/ctgp7/native_manifest.txt";
    FILE *f = std::fopen(path.c_str(), "rb");
    if (!f) {
        s.present = false;
        return false;
    }

    char line[512];
    while (std::fgets(line, sizeof line, f)) {
        size_t l = std::strlen(line);
        while (l > 0 && (line[l - 1] == '\n' || line[l - 1] == '\r')) line[--l] = '\0';
        if (l == 0 || line[0] == '#') continue;

        if (std::strncmp(line, "CUP_PAGE ", 9) == 0) {
            int idx = std::atoi(line + 9);
            const char *sp = std::strchr(line + 9, ' ');
            if (idx >= 0 && idx < 16 && sp) {
                if ((int)s.cup_pages.size() <= idx) s.cup_pages.resize(idx + 1);
                s.cup_pages[idx].title = std::string(sp + 1);
            }
        } else if (std::strncmp(line, "CUP_NAME ", 9) == 0) {
            int pg = 0, ci = 0;
            char name[128] = {};
            if (std::sscanf(line + 9, "%d %d %127[^\r\n]", &pg, &ci, name) == 3) {
                if (pg >= 0 && pg < (int)s.cup_pages.size() && ci >= 0 && ci < 8)
                    s.cup_pages[pg].cup_names[ci] = name;
            }
        } else if (std::strncmp(line, "COURSE ", 7) == 0) {
            int pg = 0, slot = 0;
            char cid[64] = {};
            if (std::sscanf(line + 7, "%d %d %63s", &pg, &slot, cid) == 3) {
                if (pg >= 0 && pg < (int)s.cup_pages.size() && slot >= 0 && slot < 32)
                    s.cup_pages[pg].course_ids[slot] = cid;
            }
        } else if (std::strncmp(line, "CHARA_PAGE ", 11) == 0) {
            const char *sep = std::strchr(line + 11, '|');
            SimplePage sp;
            if (sep) {
                sp.title = std::string(line + 11, sep - (line + 11));
                sp.subtitle = std::string(sep + 1);
            } else {
                sp.title = std::string(line + 11);
            }
            s.chara_pages.push_back(std::move(sp));
        } else if (std::strncmp(line, "KART_PAGE ", 10) == 0) {
            const char *sep = std::strchr(line + 10, '|');
            SimplePage sp;
            if (sep) {
                sp.title = std::string(line + 10, sep - (line + 10));
                sp.subtitle = std::string(sep + 1);
            } else {
                sp.title = std::string(line + 10);
            }
            s.kart_pages.push_back(std::move(sp));
        }
    }
    std::fclose(f);

    if (s.cup_pages.empty()) {
        s.present = false;
        return false;
    }

    s.present = true;

    // Install MK7 vtable hooks once (auto-detecting USA v1.2 v3152 vs USA Rev 1 / v1.1 g_amke,
    // with strict instruction-word signature verification so mismatched binaries never hook wrong code)
    if (!s.hooks_installed) {
        s.hooks_installed = true;
        struct HookSpec {
            u32 va_v12;
            u32 va_v11;
            u32 expected_word;
            void (*fn)(CPU *);
        };
        static const HookSpec kHooks[] = {
            // Phase 1: Class Select (50/100/150/Mirror + 200cc)
            {0x0049A194u, 0x00499D80u, 0xE92D41F0u, hook_class_enter},
            {0x0049A3B0u, 0x00499F9Cu, 0xE92D4038u, hook_class_decide},
            {0x0048DB90u, 0x0048D7B0u, 0xE92D4010u, hook_class_decide},
            // Phase 2: Cup Select (Original 8 + 24 CTGP-7 Cups)
            {0x0049A7ACu, 0x0049A398u, 0xE92D4070u, hook_cup_enter},
            {0x0049B21Cu, 0x0049AE08u, 0xE3510000u, hook_cup_enter},
            {0x0049A838u, 0x0049A424u, 0xE3510009u, hook_cup_decide},
            {0x0049B244u, 0x0049AE30u, 0xE59F30BCu, hook_cup_decide},
            // Phase 3: Character Select (Original 17 + CTGP-7 Pages)
            {0x0049905Cu, 0x00498C48u, 0xE3A03002u, hook_chara_enter},
            {0x00499064u, 0x00498C50u, 0xE3510000u, hook_chara_decide},
            // Phase 4: Kart Select (Original + CTGP-7 Parts)
            {0x004A7184u, 0x004A6D70u, 0xE92D4070u, hook_kart_enter},
            {0x004C21BCu, 0x004C1D78u, 0xE92D4010u, hook_kart_decide},
            // Clear overlay when returning to Main Menu / Race
            {0x00483774u, 0x004832E8u, 0xE92D41F0u, hook_clear_screen},
            {0x004910A0u, 0x00490CC0u, 0xE590326Cu, hook_clear_screen},
        };

        const u32 text_lo = g_game.text_addr;
        const u32 text_hi = g_game.text_addr + g_game.text_size;
        auto matches_profile = [&](bool use_v12) {
            for (const auto &h : kHooks) {
                const u32 va = use_v12 ? h.va_v12 : h.va_v11;
                if (va < text_lo || va + 4u > text_hi) return false;
                if (rd_le32(va) != h.expected_word) return false;
            }
            return true;
        };

        int which = -1;
        if (matches_profile(true)) which = 1;       // USA v1.2 (v3152)
        else if (matches_profile(false)) which = 0; // USA Rev 1 / v1.1 (g_amke)

        if (which >= 0) {
            for (const auto &h : kHooks) {
                rt_add_dispatch_hook(which == 1 ? h.va_v12 : h.va_v11, h.fn);
            }
            rt_log("[ctgp7] installed 13 native UI hooks (%s)\n", which == 1 ? "USA v1.2" : "USA v1.1/Rev1");
        } else {
            rt_log("[ctgp7] warning: MK7 binary revision did not match USA v1.1/v1.2 hook table; skipping UI hooks safely\n");
        }
    }

    return true;
}

inline const CupPage *current_cup_page() {
    const State &s = st();
    if (s.cup_pages.empty()) return nullptr;
    int pg = std::clamp(s.cup_page.load(std::memory_order_relaxed), 0, (int)s.cup_pages.size() - 1);
    return &s.cup_pages[pg];
}

inline const SimplePage *current_chara_page() {
    const State &s = st();
    if (s.chara_pages.empty()) return nullptr;
    int pg = std::clamp(s.chara_page.load(std::memory_order_relaxed), 0, (int)s.chara_pages.size() - 1);
    return &s.chara_pages[pg];
}

inline const SimplePage *current_kart_page() {
    const State &s = st();
    if (s.kart_pages.empty()) return nullptr;
    int pg = std::clamp(s.kart_page.load(std::memory_order_relaxed), 0, (int)s.kart_pages.size() - 1);
    return &s.kart_pages[pg];
}

}  // namespace wiiu::ctgp7_native
