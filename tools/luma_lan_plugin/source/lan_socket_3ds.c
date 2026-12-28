/*
 * Non-blocking UDP transport on Nintendo 3DS (soc:u) speaking 3DIIU-LAN v1 (UDP 24873).
 * Keeps the 3DS connected to the home Wi-Fi router so it can play directly with Wii U
 * consoles running 3Dii-U Builder MOD (and other 3DS consoles running this plugin).
 */
#include "lan_socket_3ds.h"
#include <arpa/inet.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>
#include <string.h>

#ifdef _3DS
#include <3ds.h>
#include <malloc.h>
static uint32_t *g_soc_buf = NULL;
#define SOC_ALIGN      0x1000
#define SOC_BUFFERSIZE 0x20000 /* 128 KB (safe on New 3DS & most Old 3DS titles) */
#endif

static int           g_sock = -1;
static uint64_t      g_game_id = 0;
static uint8_t       g_local_mac[6] = {0x02, 0x3D, 0x33, 0x44, 0x53, 0x01};
static char          g_nickname[32] = "Nintendo 3DS";
static d3iiu_rx_cb_t g_rx_cb = NULL;
static uint64_t      g_last_hello_ms = 0;
static d3iiu_peer_t  g_peers[D3IIU_MAX_PEERS];
static int           g_peer_count = 0;

static bool mac_is_bcast(const uint8_t m[6]) {
    return (m[0] & m[1] & m[2] & m[3] & m[4] & m[5]) == 0xFF;
}

static void send_raw(const uint8_t *buf, size_t len, uint32_t ipv4_be) {
    if (g_sock < 0) return;
    struct sockaddr_in dst;
    memset(&dst, 0, sizeof(dst));
    dst.sin_family = AF_INET;
    dst.sin_port = htons(D3IIU_LAN_PORT);
    dst.sin_addr.s_addr = ipv4_be;
    sendto(g_sock, buf, len, 0, (const struct sockaddr *)&dst, sizeof(dst));
}

bool d3iiu_soc_init(uint64_t game_id, const char *nickname, const uint8_t local_mac[6], d3iiu_rx_cb_t cb) {
    d3iiu_soc_shutdown();
    g_game_id = game_id;
    g_rx_cb = cb;
    if (local_mac) memcpy(g_local_mac, local_mac, 6);
    if (nickname && nickname[0]) {
        strncpy(g_nickname, nickname, sizeof(g_nickname) - 1);
        g_nickname[sizeof(g_nickname) - 1] = '\0';
    }

#ifdef _3DS
    g_soc_buf = (uint32_t *)memalign(SOC_ALIGN, SOC_BUFFERSIZE);
    if (!g_soc_buf) return false;
    if (R_FAILED(socInit(g_soc_buf, SOC_BUFFERSIZE))) {
        free(g_soc_buf);
        g_soc_buf = NULL;
        return false;
    }
#endif

    int s = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    if (s < 0) {
        d3iiu_soc_shutdown();
        return false;
    }
    int one = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &one, sizeof(one));
    setsockopt(s, SOL_SOCKET, SO_BROADCAST, &one, sizeof(one));
    int fl = fcntl(s, F_GETFL, 0);
    if (fl >= 0) fcntl(s, F_SETFL, fl | O_NONBLOCK);

    struct sockaddr_in bind_addr;
    memset(&bind_addr, 0, sizeof(bind_addr));
    bind_addr.sin_family = AF_INET;
    bind_addr.sin_port = htons(D3IIU_LAN_PORT);
    bind_addr.sin_addr.s_addr = htonl(INADDR_ANY);
    if (bind(s, (struct sockaddr *)&bind_addr, sizeof(bind_addr)) < 0) {
        close(s);
        d3iiu_soc_shutdown();
        return false;
    }

    g_sock = s;
    g_peer_count = 0;
    g_last_hello_ms = 0;
    return true;
}

void d3iiu_soc_shutdown(void) {
    if (g_sock >= 0) {
        close(g_sock);
        g_sock = -1;
    }
#ifdef _3DS
    if (g_soc_buf) {
        socExit();
        free(g_soc_buf);
        g_soc_buf = NULL;
    }
#endif
    g_peer_count = 0;
}

bool d3iiu_soc_send(uint8_t pkt_type, uint8_t channel, const uint8_t dst_mac[6],
                    bool broadcast, const uint8_t *payload, uint32_t payload_len) {
    if (g_sock < 0 || payload_len > D3IIU_LAN_MAX_PAYLOAD) return false;
    uint8_t wire[D3IIU_LAN_HEADER_SIZE + D3IIU_LAN_MAX_PAYLOAD];
    d3iiu_lan_frame_t f;
    f.flags = D3IIU_FLAG_FROM_3DS | (broadcast ? D3IIU_FLAG_BROADCAST : 0);
    f.packet_type = pkt_type;
    f.channel = channel;
    f.game_id = g_game_id;
    memcpy(f.src_mac, g_local_mac, 6);
    if (dst_mac) memcpy(f.dst_mac, dst_mac, 6);
    else memset(f.dst_mac, 0xFF, 6);
    f.payload_len = payload_len;
    f.payload = payload;

    const size_t n = d3iiu_lan_encode(wire, sizeof(wire), &f);
    if (!n) return false;

    if (broadcast || mac_is_bcast(f.dst_mac)) {
        send_raw(wire, n, htonl(INADDR_BROADCAST));
        for (int i = 0; i < g_peer_count; ++i) {
            send_raw(wire, n, g_peers[i].ipv4_be);
        }
        return true;
    }

    for (int i = 0; i < g_peer_count; ++i) {
        if (memcmp(g_peers[i].mac, f.dst_mac, 6) == 0) {
            send_raw(wire, n, g_peers[i].ipv4_be);
            return true;
        }
    }
    send_raw(wire, n, htonl(INADDR_BROADCAST));
    return true;
}

void d3iiu_soc_poll(uint64_t now_ms) {
    if (g_sock < 0) return;

    if (now_ms - g_last_hello_ms >= 2000) {
        g_last_hello_ms = now_ms;
        uint8_t wire[D3IIU_LAN_HEADER_SIZE + 32];
        d3iiu_lan_frame_t hello;
        hello.flags = D3IIU_FLAG_FROM_3DS | D3IIU_FLAG_BROADCAST | D3IIU_FLAG_HELLO;
        hello.packet_type = D3IIU_PKT_PEER_HELLO;
        hello.channel = 0;
        hello.game_id = g_game_id;
        memcpy(hello.src_mac, g_local_mac, 6);
        memset(hello.dst_mac, 0xFF, 6);
        hello.payload_len = (uint32_t)strlen(g_nickname);
        hello.payload = (const uint8_t *)g_nickname;
        size_t n = d3iiu_lan_encode(wire, sizeof(wire), &hello);
        if (n) send_raw(wire, n, htonl(INADDR_BROADCAST));

        /* Prune silent peers (> 8s) */
        int w = 0;
        for (int i = 0; i < g_peer_count; ++i) {
            if (now_ms - g_peers[i].last_seen_ms <= 8000) {
                if (w != i) g_peers[w] = g_peers[i];
                ++w;
            }
        }
        g_peer_count = w;
    }

    uint8_t rx[D3IIU_LAN_HEADER_SIZE + D3IIU_LAN_MAX_PAYLOAD];
    for (int burst = 0; burst < 16; ++burst) {
        struct sockaddr_in from;
        socklen_t flen = sizeof(from);
        ssize_t n = recvfrom(g_sock, rx, sizeof(rx), 0, (struct sockaddr *)&from, &flen);
        if (n < (ssize_t)D3IIU_LAN_HEADER_SIZE) break;

        d3iiu_lan_frame_t f;
        if (!d3iiu_lan_decode(rx, (size_t)n, &f)) continue;
        if (f.game_id != 0 && g_game_id != 0 && f.game_id != g_game_id) continue;
        if (memcmp(f.src_mac, g_local_mac, 6) == 0) continue;

        /* Update peer table */
        int idx = -1;
        for (int i = 0; i < g_peer_count; ++i) {
            if (memcmp(g_peers[i].mac, f.src_mac, 6) == 0) { idx = i; break; }
        }
        if (idx < 0 && g_peer_count < D3IIU_MAX_PEERS) {
            idx = g_peer_count++;
            memset(&g_peers[idx], 0, sizeof(d3iiu_peer_t));
            memcpy(g_peers[idx].mac, f.src_mac, 6);
        }
        if (idx >= 0) {
            g_peers[idx].ipv4_be = from.sin_addr.s_addr;
            g_peers[idx].last_seen_ms = now_ms;
            g_peers[idx].from_3ds = (f.flags & D3IIU_FLAG_FROM_3DS) != 0;
            if (f.packet_type == D3IIU_PKT_PEER_HELLO && f.payload && f.payload_len > 0) {
                size_t cp = f.payload_len < 31 ? f.payload_len : 31;
                memcpy(g_peers[idx].nickname, f.payload, cp);
                g_peers[idx].nickname[cp] = '\0';
            }
        }

        if (f.packet_type == D3IIU_PKT_PEER_HELLO) continue;
        if (!mac_is_bcast(f.dst_mac) && memcmp(f.dst_mac, g_local_mac, 6) != 0) continue;
        if (g_rx_cb) g_rx_cb(&f, from.sin_addr.s_addr);
    }
}

int d3iiu_soc_peer_count(void) {
    return g_peer_count;
}
