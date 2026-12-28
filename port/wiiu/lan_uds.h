#pragma once
// Direct LAN UDP transport (3DIIU-LAN v1, UDP port 24873) for Wii U <-> Wii U
// and real 3DS (Luma3DS plugin) local multiplayer, cleanly coexisting with Citra rooms.

#include "azl/uds_frames.hpp"
#include <atomic>
#include <cstdint>
#include <functional>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

namespace wiiu::lan_uds {

inline constexpr uint16_t kLanPort = 24873;
inline constexpr uint32_t kLanMagic = 0x33444C31u; // "3DL1"
inline constexpr uint8_t kTypePeerHello = 0xFE;
inline constexpr uint8_t kFlagBroadcast = 0x01;
inline constexpr uint8_t kFlagHello = 0x02;
inline constexpr uint8_t kFlagFrom3ds = 0x04;
inline constexpr size_t kHeaderSize = 32;
inline constexpr size_t kMaxPayload = 2048;

struct PeerSummary {
    azl::Mac mac{};
    std::string nickname;
    bool from_3ds = false;
    uint32_t ipv4_be = 0;
    uint64_t last_seen_ms = 0;
};

// Returns true if this WUP was compiled with the experimental LAN multiplayer toggle enabled.
bool feature_enabled_in_content();

class LanTransport {
public:
    using WifiCallback = std::function<void(const azl::WifiPacket &)>;
    using TickCallback = std::function<void(uint64_t now_ms)>;

    LanTransport() = default;
    ~LanTransport() { Stop(); }

    LanTransport(const LanTransport &) = delete;
    LanTransport &operator=(const LanTransport &) = delete;

    void SetWifiCallback(WifiCallback cb) { wifi_cb_ = std::move(cb); }
    void SetTickCallback(TickCallback cb) { tick_cb_ = std::move(cb); }

    bool Start(uint64_t game_id, const std::string &nickname, const std::string &console_id_hex);
    void Stop();

    bool active() const { return running_.load(std::memory_order_acquire); }
    azl::Mac mac() const { return local_mac_; }
    std::string status_text() const;
    std::vector<PeerSummary> peers() const;

    bool SendWifiPacket(const azl::WifiPacket &packet);

private:
    void WorkerLoop();
    void SendHelloLocked(int sock);
    void SendRawTo(int sock, const uint8_t *buf, size_t len, uint32_t ipv4_be);
    static uint64_t NowMs();
    static azl::Mac DeriveMac(const std::string &console_id_hex);

    WifiCallback wifi_cb_;
    TickCallback tick_cb_;

    std::atomic<bool> running_{false};
    std::atomic<bool> stop_req_{false};
    int sock_ = -1;
    std::thread worker_;

    uint64_t game_id_ = 0;
    std::string nickname_;
    azl::Mac local_mac_{};

    mutable std::mutex peers_mtx_;
    std::vector<PeerSummary> peers_;
    std::mutex send_mtx_;
};

} // namespace wiiu::lan_uds
