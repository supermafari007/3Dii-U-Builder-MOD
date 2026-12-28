// Where the 3DS's two screens go on the Wii U's TV and GamePad: the options menu's TV and GAMEPAD lines (settings.ini's tv_layout and
// pad_layout), which split the screens either way between the two or put both on one, as the Wii U's DS Virtual Console lets a player do.
// Only arithmetic, so tools/test_screen_layouts.cpp can check every layout on every screen size.
#pragma once
#include <algorithm>
#include <cstdint>

namespace screens {
struct Rect {
    uint32_t x, y, w, h;
    // How the screen is turned inside the rect: 0 upright, 1 a quarter turn clockwise, 3 a quarter turn counter-clockwise.
    uint32_t turn = 0;
};

// A point of a rect, as fractions of its width and height, as the same point of the screen shown in it.
inline void screen_point(uint32_t turn, float dx, float dy, float &sx, float &sy) {
    if (turn == 3) sx = 1 - dy, sy = dx;       // counter-clockwise: top edge on the left
    else if (turn == 1) sx = dy, sy = 1 - dx;  // clockwise: top edge on the right
    else sx = dx, sy = dy;
}

// TV layouts: 0 top alone, 1 side by side, 2 stacked, 3 top large + bottom small, 4 bottom alone, 5 bottom large + top small,
// 6 top stretched 16:9, 7 book (touch right), 8 book (touch left).
constexpr int kTvLayouts = 9;
constexpr int kTvOrder[kTvLayouts] = {0, 6, 4, 1, 2, 3, 5, 7, 8};

inline void book_rect(bool right, int which, uint32_t dw, uint32_t dh, Rect &r, Rect &own) {
    const float k = std::min(dw / 480.0f, dh / 400.0f);
    const uint32_t w = (uint32_t)(240 * k), th = (uint32_t)(400 * k), bh = (uint32_t)(320 * k), x0 = (dw - 2 * w) / 2;
    const bool first = (which == 0) == right;
    r = Rect{first ? x0 : x0 + w, (dh - (which ? bh : th)) / 2, w, which ? bh : th, right ? 3u : 1u};
    own = first ? Rect{0, 0, x0 + w, dh} : Rect{x0 + w, 0, dw - x0 - w, dh};
}

inline int next_tv_layout(int layout, int dir) {
    int at = 0;
    while (at < kTvLayouts - 1 && kTvOrder[at] != layout) at++;
    return kTvOrder[(at + dir + kTvLayouts) % kTvLayouts];
}

inline bool tv_rect(int layout, int which, uint32_t tw, uint32_t th, Rect &r) {
    auto fit = [&](float w, float h) { return std::min(tw / w, th / h); };
    switch (layout) {
    case 1: {  // side by side: 720x240
        const float k = fit(720, 240);
        const uint32_t x0 = (uint32_t)((tw - 720 * k) / 2), y = (uint32_t)((th - 240 * k) / 2);
        r = which == 0 ? Rect{x0, y, (uint32_t)(400 * k), (uint32_t)(240 * k)} : Rect{x0 + (uint32_t)(400 * k), y, (uint32_t)(320 * k), (uint32_t)(240 * k)};
        return true;
    }
    case 2: {  // stacked: 400x480
        const float k = fit(400, 480);
        const uint32_t y0 = (uint32_t)((th - 480 * k) / 2);
        r = which == 0 ? Rect{(uint32_t)((tw - 400 * k) / 2), y0, (uint32_t)(400 * k), (uint32_t)(240 * k)}
                       : Rect{(uint32_t)((tw - 320 * k) / 2), y0 + (uint32_t)(240 * k), (uint32_t)(320 * k), (uint32_t)(240 * k)};
        return true;
    }
    case 3: {  // top large, bottom small: 560x240
        const float k = fit(560, 240);
        const uint32_t x0 = (uint32_t)((tw - 560 * k) / 2), y = (uint32_t)((th - 240 * k) / 2);
        r = which == 0 ? Rect{x0, y, (uint32_t)(400 * k), (uint32_t)(240 * k)}
                       : Rect{x0 + (uint32_t)(400 * k), y + (uint32_t)(120 * k), (uint32_t)(160 * k), (uint32_t)(120 * k)};
        return true;
    }
    case 6:  // top stretched 16:9
        if (which) return false;
        r = Rect{0, 0, tw, th};
        return true;
    case 4:  // bottom alone
        if (!which) return false;
        r = Rect{(tw - th * 4 / 3) / 2, 0, th * 4 / 3, th};
        return true;
    case 5: {  // bottom large, top small: 520x240
        const float k = fit(520, 240);
        const uint32_t x0 = (uint32_t)((tw - 520 * k) / 2), y = (uint32_t)((th - 240 * k) / 2);
        r = which == 1 ? Rect{x0, y, (uint32_t)(320 * k), (uint32_t)(240 * k)} : Rect{x0 + (uint32_t)(320 * k), y, (uint32_t)(200 * k), (uint32_t)(120 * k)};
        return true;
    }
    case 7:
    case 8: {  // book layouts (7=touch right, 8=touch left)
        Rect own;
        book_rect(layout == 7, which, tw, th, r, own);
        return true;
    }
    default:  // top alone
        if (which) return false;
        r = Rect{(tw - th * 5 / 3) / 2, 0, th * 5 / 3, th};
        return true;
    }
}

// GamePad layouts (MOD-compatible numbering):
// 0 bottom (4:3), 1 top (5:3), 2 stacked, 3 side by side, 4 top 16:9,
// 5 bottom 16:9 (preserved for existing MOD settings.ini compatibility!),
// 6 book (touch right), 7 book (touch left), 8 bottom large + top small, 9 top large + bottom small.
constexpr int kPadLayouts = 10;
constexpr int kPadOrder[kPadLayouts] = {0, 5, 1, 4, 2, 3, 9, 8, 6, 7};
inline int next_pad_layout(int layout, int dir) {
    int at = 0;
    while (at < kPadLayouts - 1 && kPadOrder[at] != layout) at++;
    return kPadOrder[(at + dir + kPadLayouts) % kPadLayouts];
}

inline bool pad_rect(int layout, int which, uint32_t dw, uint32_t dh, Rect &r, Rect &own) {
    switch (layout) {
    case 5:  // bottom stretched 16:9 (MOD default ID 5 preserved)
        if (!which) return false;
        r = own = Rect{0, 0, dw, dh};
        return true;
    case 4:  // top stretched 16:9
        if (which) return false;
        r = own = Rect{0, 0, dw, dh};
        return true;
    case 1:  // top 5:3
        if (which) return false;
        r = Rect{(dw - 800) / 2, (dh - 480) / 2, 800, 480};
        own = Rect{0, 0, dw, dh};
        return true;
    case 2:  // stacked
        r = which ? Rect{(dw - 320) / 2, dh / 2, 320, 240} : Rect{(dw - 400) / 2, dh / 2 - 240, 400, 240};
        own = which ? Rect{0, dh / 2, dw, dh - dh / 2} : Rect{0, 0, dw, dh / 2};
        return true;
    case 3: {  // side by side: 720x240
        const float k = std::min(dw / 720.0f, dh / 240.0f);
        const uint32_t tw = (uint32_t)(400 * k), bw = (uint32_t)(320 * k), h = (uint32_t)(240 * k), x0 = (dw - tw - bw) / 2, y = (dh - h) / 2;
        r = which ? Rect{x0 + tw, y, bw, h} : Rect{x0, y, tw, h};
        own = which ? Rect{x0 + tw, 0, dw - x0 - tw, dh} : Rect{0, 0, x0 + tw, dh};
        return true;
    }
    case 9: {  // top large + bottom small: 560x240
        const float k = std::min(dw / 560.0f, dh / 240.0f);
        const uint32_t tw = (uint32_t)(400 * k), th = (uint32_t)(240 * k), bw = (uint32_t)(160 * k), bh = (uint32_t)(120 * k);
        const uint32_t x0 = (dw - tw - bw) / 2, y = (dh - th) / 2;
        r = which ? Rect{x0 + tw, y + th - bh, bw, bh} : Rect{x0, y, tw, th};
        own = which ? Rect{x0 + tw, 0, dw - x0 - tw, dh} : Rect{0, 0, x0 + tw, dh};
        return true;
    }
    case 8: {  // bottom large + top small: 520x240
        const float k = std::min(dw / 520.0f, dh / 240.0f);
        const uint32_t bw = (uint32_t)(320 * k), bh = (uint32_t)(240 * k), tw = (uint32_t)(200 * k), th = (uint32_t)(120 * k);
        const uint32_t x0 = (dw - bw - tw) / 2, y = (dh - bh) / 2;
        r = which ? Rect{x0, y, bw, bh} : Rect{x0 + bw, y, tw, th};
        own = which ? Rect{0, 0, x0 + bw, dh} : Rect{x0 + bw, 0, dw - x0 - bw, dh};
        return true;
    }
    case 6:
    case 7:  // book layouts (6=touch right, 7=touch left)
        book_rect(layout == 6, which, dw, dh, r, own);
        return true;
    default:  // bottom 4:3
        if (!which) return false;
        r = Rect{(dw - 640) / 2, (dh - 480) / 2, 640, 480};
        own = Rect{0, 0, dw, dh};
        return true;
    }
}

inline bool tv_touch(int layout, uint32_t x, uint32_t y, uint32_t tw, uint32_t th, uint32_t &tx, uint32_t &ty) {
    Rect r;
    if (!tv_rect(layout, 1, tw, th, r) || x < r.x || x >= r.x + r.w || y < r.y || y >= r.y + r.h) return false;
    if (r.turn) {
        float sx, sy;
        screen_point(r.turn, (x - r.x + 0.5f) / r.w, (y - r.y + 0.5f) / r.h, sx, sy);
        tx = std::min((uint32_t)(sx * 320), 319u);
        ty = std::min((uint32_t)(sy * 240), 239u);
        return true;
    }
    tx = (x - r.x) * 320 / r.w;
    ty = (y - r.y) * 240 / r.h;
    return true;
}

inline bool pad_touch(int layout, uint32_t x, uint32_t y, uint32_t dw, uint32_t dh, uint32_t &tx, uint32_t &ty) {
    Rect r, own;
    if (!pad_rect(layout, 1, dw, dh, r, own) || x < r.x || x >= r.x + r.w || y < r.y || y >= r.y + r.h) return false;
    if (!r.turn && r.w >= 320 && r.h >= 240) {
        tx = (x - r.x) * 320 / r.w;
        ty = (y - r.y) * 240 / r.h;
        return true;
    }
    float sx, sy;
    screen_point(r.turn, (x - r.x + 0.5f) / r.w, (y - r.y + 0.5f) / r.h, sx, sy);
    tx = std::min((uint32_t)(sx * 320), 319u);
    ty = std::min((uint32_t)(sy * 240), 239u);
    return true;
}
}  // namespace screens
