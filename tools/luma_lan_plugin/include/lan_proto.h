#pragma once
/*
 * 3DIIU-LAN v1 wire protocol (UDP port 24873)
 * Shared between:
 *   - 3Dii-U Builder MOD Wii U runtime (port/wiiu/lan_uds.h / lan_uds.cpp)
 *   - Nintendo 3DS Luma3DS LAN Bridge plugin (tools/luma_lan_plugin/)
 *
 * Frame layout (all multi-byte integers are big-endian):
 *   [0..3]   uint32_t magic       = 0x33444C31 ("3DL1")
 *   [4]      uint8_t  flags       = bit0: broadcast, bit1: hello, bit2: from_3ds
 *   [5]      uint8_t  packet_type = 0..5 (WifiPacket::Type) or 0xFE (PeerHello)
 *   [6]      uint8_t  channel     = UDS channel (0..15)
 *   [7]      uint8_t  reserved    = 0
 *   [8..15]  uint64_t game_id     = 3DS Program ID (e.g. 0x0004000000030800)
 *   [16..21] uint8_t  src_mac[6]  = transmitter MAC
 *   [22..27] uint8_t  dst_mac[6]  = destination MAC (FF:FF:FF:FF:FF:FF = broadcast)
 *   [28..31] uint32_t payload_len = byte length of payload (<= 2048)
 *   [32..]   uint8_t  payload[]   = raw WifiPacket::data or UTF-8 nickname (PeerHello)
 */

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define D3IIU_LAN_PORT        24873u
#define D3IIU_LAN_MAGIC       0x33444C31u
#define D3IIU_LAN_HEADER_SIZE 32u
#define D3IIU_LAN_MAX_PAYLOAD 2048u

#define D3IIU_FLAG_BROADCAST  0x01u
#define D3IIU_FLAG_HELLO      0x02u
#define D3IIU_FLAG_FROM_3DS   0x04u

#define D3IIU_PKT_BEACON      0x00u
#define D3IIU_PKT_DATA        0x01u
#define D3IIU_PKT_AUTH        0x02u
#define D3IIU_PKT_ASSOC_RESP  0x03u
#define D3IIU_PKT_DEAUTH      0x04u
#define D3IIU_PKT_NODEMAP     0x05u
#define D3IIU_PKT_PEER_HELLO  0xFEu

typedef struct {
    uint8_t  flags;
    uint8_t  packet_type;
    uint8_t  channel;
    uint64_t game_id;
    uint8_t  src_mac[6];
    uint8_t  dst_mac[6];
    uint32_t payload_len;
    const uint8_t *payload;
} d3iiu_lan_frame_t;

static inline void d3iiu_put_be32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v >> 24);
    p[1] = (uint8_t)(v >> 16);
    p[2] = (uint8_t)(v >> 8);
    p[3] = (uint8_t)(v);
}

static inline void d3iiu_put_be64(uint8_t *p, uint64_t v) {
    d3iiu_put_be32(p, (uint32_t)(v >> 32));
    d3iiu_put_be32(p + 4, (uint32_t)(v));
}

static inline uint32_t d3iiu_get_be32(const uint8_t *p) {
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16) |
           ((uint32_t)p[2] << 8)  | ((uint32_t)p[3]);
}

static inline uint64_t d3iiu_get_be64(const uint8_t *p) {
    return ((uint64_t)d3iiu_get_be32(p) << 32) | (uint64_t)d3iiu_get_be32(p + 4);
}

static inline size_t d3iiu_lan_encode(uint8_t *out, size_t out_cap, const d3iiu_lan_frame_t *f) {
    if (!out || !f || f->payload_len > D3IIU_LAN_MAX_PAYLOAD) return 0;
    const size_t total = D3IIU_LAN_HEADER_SIZE + f->payload_len;
    if (out_cap < total) return 0;
    d3iiu_put_be32(out + 0, D3IIU_LAN_MAGIC);
    out[4] = f->flags;
    out[5] = f->packet_type;
    out[6] = f->channel;
    out[7] = 0;
    d3iiu_put_be64(out + 8, f->game_id);
    memcpy(out + 16, f->src_mac, 6);
    memcpy(out + 22, f->dst_mac, 6);
    d3iiu_put_be32(out + 28, f->payload_len);
    if (f->payload_len && f->payload) {
        memcpy(out + D3IIU_LAN_HEADER_SIZE, f->payload, f->payload_len);
    }
    return total;
}

static inline int d3iiu_lan_decode(const uint8_t *buf, size_t len, d3iiu_lan_frame_t *out) {
    if (!buf || !out || len < D3IIU_LAN_HEADER_SIZE) return 0;
    if (d3iiu_get_be32(buf + 0) != D3IIU_LAN_MAGIC) return 0;
    const uint32_t plen = d3iiu_get_be32(buf + 28);
    if (plen > D3IIU_LAN_MAX_PAYLOAD || len < D3IIU_LAN_HEADER_SIZE + plen) return 0;
    out->flags = buf[4];
    out->packet_type = buf[5];
    out->channel = buf[6];
    out->game_id = d3iiu_get_be64(buf + 8);
    memcpy(out->src_mac, buf + 16, 6);
    memcpy(out->dst_mac, buf + 22, 6);
    out->payload_len = plen;
    out->payload = plen ? (buf + D3IIU_LAN_HEADER_SIZE) : NULL;
    return 1;
}
