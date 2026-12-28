#include "lan_uds.h"
#ifdef __WIIU__
#include <coreinit/debug.h>
#include <coreinit/time.h>
#include <arpa/inet.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>
#include <algorithm>
#include <chrono>
#include <cstring>
#include <fstream>

namespace wiiu::lan_uds {
namespace {

inline void put_be32(uint8_t *p, uint32_t v) {
    p[0] = uint8_t(v >> 24);
    p[1] = uint8_t(v >> 16);
    p[2] = uint8_t(v >> 8);
    p[3] = uint8_t(v);
}

inline void put_be64(uint8_t *p, uint64_t v) {
    put_be32(p, uint32_t(v >> 32));
    put_be32(p + 4, uint32_t(v));
}

inline uint32_t get_be32(const uint8_t *p) {
    return (uint32_t(p[0]) << 24) | (uint32_t(p[1]) << 16) | (uint32_t(p[2]) << 8) | uint32_t(p[3]);
}

inline uint64_t get_be64(const uint8_t *p) {
    return (uint64_t(get_be32(p)) << 32) | uint64_t(get_be32(p + 4));
}

inline bool is_broadcast_mac(const azl::Mac &m) {
    return m[0] == 0xFF && m[1] == 0xFF && m[2] == 0xFF &&
           m[3] == 0xFF && m[4] == 0xFF && m[5] == 0xFF;
}

} // namespace

bool feature_enabled_in_content() {
    static int cached = -1;
    if (cached >= 0) return cached == 1;
    std::ifstream f("/vol/content/lan_uds_enabled.txt");
    std::string line;
    if (f && std::getline(f, line)) {
        while (!line.empty() && (line.back() == '\r' || line.back() == '\n' || line.back() == ' '))
            line.pop_back();
        cached = (line == "1") ? 1 : 0;
    } else {
        cached = 0;
    }
    return cached == 1;
}

uint64_t LanTransport::NowMs() {
    return uint64_t(OSTicksToMilliseconds(OSGetSystemTime()));
}

azl::Mac LanTransport::DeriveMac(const std::string &console_id_hex) {
    uint64_t h = 0xCBF29CE484222325ULL;
    for (unsigned char c : console_id_hex) {
        h ^= c;
        h *= 0x100000001B3ULL;
    }
    if (console_id_hex.empty()) {
        h ^= uint64_t(OSGetSystemTime());
        h *= 0x100000001B3ULL;
    }
    azl::Mac m{};
    m[0] = 0x02; // locally administered unicast MAC
    m[1] = 0x3D;
    m[2] = uint8_t((h >> 24) & 0xFF);
    m[3] = uint8_t((h >> 16) & 0xFF);
    m[4] = uint8_t((h >> 8) & 0xFF);
    m[5] = uint8_t(h & 0xFF);
    return m;
}

bool LanTransport::Start(uint64_t game_id, const std::string &nickname, const std::string &console_id_hex) {
    Stop();
    game_id_ = game_id;
    nickname_ = nickname.empty() ? "Wii U" : nickname.substr(0, 24);
    local_mac_ = DeriveMac(console_id_hex);

    int s = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    if (s < 0) {
        OSReport("[lan-uds] socket() failed\n");
        return false;
    }
    int one = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
    setsockopt(s, SOL_SOCKET, SO_BROADCAST, &one, sizeof(one));
    int flags = fcntl(s, F_GETFL, 0);
    if (flags >= 0) fcntl(s, F_SETFL, flags | O_NONBLOCK);

    sockaddr_in bind_addr{};
    bind_addr.sin_family = AF_INET;
    bind_addr.sin_port = htons(kLanPort);
    bind_addr.sin_addr.s_addr = htonl(INADDR_ANY);
    if (bind(s, reinterpret_cast<sockaddr *>(&bind_addr), sizeof(bind_addr)) < 0) {
        OSReport("[lan-uds] bind(UDP %u) failed\n", unsigned(kLanPort));
        close(s);
        return false;
    }

    sock_ = s;
    stop_req_.store(false, std::memory_order_release);
    running_.store(true, std::memory_order_release);
    worker_ = std::thread(&LanTransport::WorkerLoop, this);
    OSReport("[lan-uds] started on UDP %u (game=%016llx mac=%02x:%02x:%02x:%02x:%02x:%02x)\n",
             unsigned(kLanPort), (unsigned long long)game_id_,
             local_mac_[0], local_mac_[1], local_mac_[2], local_mac_[3], local_mac_[4], local_mac_[5]);
    return true;
}

void LanTransport::Stop() {
    stop_req_.store(true, std::memory_order_release);
    running_.store(false, std::memory_order_release);
    if (worker_.joinable()) {
        worker_.join();
    }
    if (sock_ >= 0) {
        close(sock_);
        sock_ = -1;
    }
    std::lock_guard<std::mutex> lk(peers_mtx_);
    peers_.clear();
}

std::string LanTransport::status_text() const {
    if (!active()) return "LAN Idle";
    std::lock_guard<std::mutex> lk(peers_mtx_);
    return "LAN Active (" + std::to_string(peers_.size()) + " peers)";
}

std::vector<PeerSummary> LanTransport::peers() const {
    std::lock_guard<std::mutex> lk(peers_mtx_);
    return peers_;
}

void LanTransport::SendRawTo(int sock, const uint8_t *buf, size_t len, uint32_t ipv4_be) {
    sockaddr_in dst{};
    dst.sin_family = AF_INET;
    dst.sin_port = htons(kLanPort);
    dst.sin_addr.s_addr = ipv4_be;
    sendto(sock, buf, len, 0, reinterpret_cast<const sockaddr *>(&dst), sizeof(dst));
}

void LanTransport::SendHelloLocked(int sock) {
    uint8_t frame[kHeaderSize + 32];
    const size_t nlen = std::min<size_t>(nickname_.size(), 32);
    put_be32(frame + 0, kLanMagic);
    frame[4] = kFlagBroadcast | kFlagHello;
    frame[5] = kTypePeerHello;
    frame[6] = 0;
    frame[7] = 0;
    put_be64(frame + 8, game_id_);
    std::memcpy(frame + 16, local_mac_.data(), 6);
    std::memset(frame + 22, 0xFF, 6);
    put_be32(frame + 28, uint32_t(nlen));
    if (nlen) std::memcpy(frame + kHeaderSize, nickname_.data(), nlen);
    SendRawTo(sock, frame, kHeaderSize + nlen, htonl(INADDR_BROADCAST));
}

bool LanTransport::SendWifiPacket(const azl::WifiPacket &packet) {
    if (!active() || sock_ < 0) return false;
    if (packet.data.size() > kMaxPayload) return false;

    uint8_t frame[kHeaderSize + kMaxPayload];
    const uint32_t plen = uint32_t(packet.data.size());
    const bool bcast = packet.broadcast_flag || packet.type == azl::WifiPacket::Type::Beacon ||
                       is_broadcast_mac(packet.destination_address);

    put_be32(frame + 0, kLanMagic);
    frame[4] = bcast ? kFlagBroadcast : 0;
    frame[5] = uint8_t(packet.type);
    frame[6] = packet.channel;
    frame[7] = 0;
    put_be64(frame + 8, game_id_);
    std::memcpy(frame + 16, local_mac_.data(), 6);
    std::memcpy(frame + 22, packet.destination_address.data(), 6);
    put_be32(frame + 28, plen);
    if (plen) std::memcpy(frame + kHeaderSize, packet.data.data(), plen);

    const size_t total = kHeaderSize + plen;
    std::lock_guard<std::mutex> send_lk(send_mtx_);
    if (sock_ < 0) return false;

    if (bcast) {
        SendRawTo(sock_, frame, total, htonl(INADDR_BROADCAST));
        // Also unicast to known LAN peers in case a router drops Wi-Fi UDP broadcast bursts.
        std::vector<uint32_t> ips;
        {
            std::lock_guard<std::mutex> plk(peers_mtx_);
            ips.reserve(peers_.size());
            for (const auto &p : peers_) ips.push_back(p.ipv4_be);
        }
        for (uint32_t ip : ips) {
            SendRawTo(sock_, frame, total, ip);
        }
        return true;
    }

    uint32_t target_ip = 0;
    {
        std::lock_guard<std::mutex> plk(peers_mtx_);
        for (const auto &p : peers_) {
            if (p.mac == packet.destination_address) {
                target_ip = p.ipv4_be;
                break;
            }
        }
    }
    SendRawTo(sock_, frame, total, target_ip ? target_ip : htonl(INADDR_BROADCAST));
    return true;
}

void LanTransport::WorkerLoop() {
    uint8_t rx[kHeaderSize + kMaxPayload];
    uint64_t last_hello = 0;
    while (!stop_req_.load(std::memory_order_acquire)) {
        const uint64_t now = NowMs();
        if (now - last_hello >= 2000) {
            last_hello = now;
            {
                std::lock_guard<std::mutex> send_lk(send_mtx_);
                if (sock_ >= 0) SendHelloLocked(sock_);
            }
            // Expire peers silent for > 8 seconds
            std::lock_guard<std::mutex> plk(peers_mtx_);
            peers_.erase(std::remove_if(peers_.begin(), peers_.end(),
                [now](const PeerSummary &p) { return now - p.last_seen_ms > 8000; }), peers_.end());
        }

        // Drain all pending UDP datagrams
        for (int burst = 0; burst < 32; ++burst) {
            sockaddr_in from{};
            socklen_t from_len = sizeof(from);
            const ssize_t n = recvfrom(sock_, rx, sizeof(rx), 0, reinterpret_cast<sockaddr *>(&from), &from_len);
            if (n < ssize_t(kHeaderSize)) break;
            if (get_be32(rx + 0) != kLanMagic) continue;

            const uint8_t flags = rx[4];
            const uint8_t ptype = rx[5];
            const uint8_t channel = rx[6];
            const uint64_t gid = get_be64(rx + 8);
            if (gid != 0 && game_id_ != 0 && gid != game_id_) continue;

            azl::Mac src_mac{}, dst_mac{};
            std::memcpy(src_mac.data(), rx + 16, 6);
            std::memcpy(dst_mac.data(), rx + 22, 6);
            if (src_mac == local_mac_) continue; // ignore own broadcast echo

            const uint32_t plen = get_be32(rx + 28);
            if (plen > kMaxPayload || size_t(n) < kHeaderSize + plen) continue;

            // Learn / refresh peer entry
            {
                std::lock_guard<std::mutex> plk(peers_mtx_);
                auto it = std::find_if(peers_.begin(), peers_.end(),
                    [&src_mac](const PeerSummary &p) { return p.mac == src_mac; });
                if (it == peers_.end()) {
                    PeerSummary ps;
                    ps.mac = src_mac;
                    ps.ipv4_be = from.sin_addr.s_addr;
                    ps.from_3ds = (flags & kFlagFrom3ds) != 0;
                    ps.last_seen_ms = now;
                    ps.nickname = (ptype == kTypePeerHello && plen > 0)
                        ? std::string(reinterpret_cast<const char *>(rx + kHeaderSize), plen)
                        : (ps.from_3ds ? "Nintendo 3DS" : "Wii U");
                    peers_.push_back(std::move(ps));
                } else {
                    it->ipv4_be = from.sin_addr.s_addr;
                    it->last_seen_ms = now;
                    if (flags & kFlagFrom3ds) it->from_3ds = true;
                    if (ptype == kTypePeerHello && plen > 0) {
                        it->nickname.assign(reinterpret_cast<const char *>(rx + kHeaderSize), plen);
                    }
                }
            }

            if (ptype == kTypePeerHello) continue;
            if (ptype > uint8_t(azl::WifiPacket::Type::NodeMap)) continue;
            if (!is_broadcast_mac(dst_mac) && dst_mac != local_mac_) continue;

            if (wifi_cb_) {
                azl::WifiPacket pkt;
                pkt.type = static_cast<azl::WifiPacket::Type>(ptype);
                pkt.channel = channel;
                pkt.transmitter_address = src_mac;
                pkt.destination_address = dst_mac;
                pkt.broadcast_flag = (flags & kFlagBroadcast) != 0;
                pkt.data.assign(rx + kHeaderSize, rx + kHeaderSize + plen);
                wifi_cb_(pkt);
            }
        }

        if (tick_cb_) tick_cb_(now);
        std::this_thread::sleep_for(std::chrono::milliseconds(6));
    }
}

} // namespace wiiu::lan_uds
#else
namespace wiiu::lan_uds {
bool feature_enabled_in_content() { return false; }
bool LanTransport::Start(uint64_t, const std::string &, const std::string &) { return false; }
void LanTransport::Stop() {}
std::string LanTransport::status_text() const { return "LAN Idle"; }
std::vector<PeerSummary> LanTransport::peers() const { return {}; }
bool LanTransport::SendWifiPacket(const azl::WifiPacket &) { return false; }
} // namespace wiiu::lan_uds
#endif
