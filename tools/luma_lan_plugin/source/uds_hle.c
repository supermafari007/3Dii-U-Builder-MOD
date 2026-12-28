#include "uds_hle.h"
#include <string.h>

/* 3DS nwm::UDS connection status values (matching Citra / 3dsrecomp) */
enum {
    UDS_STATUS_NOT_INIT      = 1,
    UDS_STATUS_IDLE          = 3,
    UDS_STATUS_HOSTING       = 6,
    UDS_STATUS_CONNECTED     = 9,
};

typedef struct {
    bool active;
    uint8_t mac[6];
    uint16_t node_id;
    uint64_t last_seen_ms;
    uint16_t beacon_len;
    uint8_t beacon_data[D3IIU_LAN_MAX_PAYLOAD];
} beacon_slot_t;

typedef struct {
    bool active;
    uint16_t src_node_id;
    uint16_t len;
    uint8_t data[D3IIU_LAN_MAX_PAYLOAD];
} rx_pkt_t;

typedef struct {
    bool bound;
    uint32_t bind_node_id;
    uint8_t data_channel;
    uint16_t network_node_id;
    uint32_t recv_event;
    uint32_t r_head;
    uint32_t r_tail;
    rx_pkt_t ring[UDS_HLE_RING_CAP];
} bind_slot_t;

typedef struct {
    bool connected;
    uint16_t node_id;
    uint8_t mac[6];
    uint8_t node_info[40]; /* 3DS UDS NodeInformation struct (40 bytes) */
} peer_node_t;

static struct {
    uds_hle_hooks_t hooks;
    bool initialized;
    uint32_t status;
    uint32_t status_event;
    uint16_t local_node_id;
    uint8_t max_nodes;
    uint8_t cur_nodes;
    uint8_t channel;
    uint8_t host_mac[6];
    uint8_t app_data[200];
    uint8_t app_data_len;
    uint8_t network_struct[0x94];
    uint64_t last_beacon_tx_ms;
    peer_node_t nodes[UDS_HLE_MAX_NODES];
    bind_slot_t binds[UDS_HLE_MAX_BINDS];
    beacon_slot_t beacons[UDS_HLE_MAX_BEACONS];
} g;

static uint64_t now_ms_safe(void) {
    return g.hooks.now_ms_cb ? g.hooks.now_ms_cb() : 0;
}

static void signal_evt(uint32_t h) {
    if (h && g.hooks.signal_cb) g.hooks.signal_cb(h);
}

static uint32_t make_evt(void) {
    return g.hooks.create_event_cb ? g.hooks.create_event_cb() : 0x7F3DE001u;
}

static void send_frame(uint8_t pkt_type, const uint8_t dst_mac[6], uint8_t channel,
                       const uint8_t *payload, uint16_t len) {
    if (!g.hooks.tx_cb || len > D3IIU_LAN_MAX_PAYLOAD) return;
    d3iiu_lan_frame_t f;
    memset(&f, 0, sizeof(f));
    f.packet_type = pkt_type;
    f.channel = channel;
    f.flags = D3IIU_FLAG_FROM_3DS;
    if (dst_mac) {
        memcpy(f.dst_mac, dst_mac, 6);
    } else {
        memset(f.dst_mac, 0xFF, 6);
        f.flags |= D3IIU_FLAG_BROADCAST;
    }
    memcpy(f.src_mac, g.hooks.local_mac, 6);
    f.game_id = g.hooks.title_id;
    f.payload_len = len;
    f.payload = payload;
    g.hooks.tx_cb(&f);
}

static void rebuild_host_beacon_and_send(void) {
    /* Compact UDS beacon payload: 0x94 NetworkStruct + app_data_len + app_data */
    uint8_t buf[0x94 + 2 + sizeof(g.app_data)];
    memcpy(buf, g.network_struct, 0x94);
    buf[0x94] = g.cur_nodes;
    buf[0x95] = g.app_data_len;
    if (g.app_data_len > 0) memcpy(buf + 0x96, g.app_data, g.app_data_len);
    send_frame(D3IIU_PKT_BEACON, NULL, g.channel, buf, (uint16_t)(0x96 + g.app_data_len));
}

static uint16_t add_or_find_peer(const uint8_t mac[6]) {
    for (int i = 0; i < UDS_HLE_MAX_NODES; i++) {
        if (g.nodes[i].connected && memcmp(g.nodes[i].mac, mac, 6) == 0) {
            return g.nodes[i].node_id;
        }
    }
    for (int i = 1; i < UDS_HLE_MAX_NODES; i++) {
        if (!g.nodes[i].connected) {
            g.nodes[i].connected = true;
            g.nodes[i].node_id = (uint16_t)(i + 1);
            memcpy(g.nodes[i].mac, mac, 6);
            memset(g.nodes[i].node_info, 0, sizeof(g.nodes[i].node_info));
            g.nodes[i].node_info[0x08] = (uint8_t)(g.nodes[i].node_id & 0xFF);
            g.nodes[i].node_info[0x09] = (uint8_t)(g.nodes[i].node_id >> 8);
            g.cur_nodes++;
            signal_evt(g.status_event);
            return g.nodes[i].node_id;
        }
    }
    return 0;
}

void uds_hle_init(const uds_hle_hooks_t *hooks) {
    memset(&g, 0, sizeof(g));
    if (hooks) g.hooks = *hooks;
    g.status = UDS_STATUS_NOT_INIT;
    g.channel = 6;
    g.max_nodes = 8;
}

void uds_hle_reset(void) {
    uds_hle_hooks_t saved = g.hooks;
    uds_hle_init(&saved);
}

void uds_hle_on_lan_frame(const d3iiu_lan_frame_t *frame) {
    if (!frame || !g.initialized) return;
    if (memcmp(frame->src_mac, g.hooks.local_mac, 6) == 0) return;

    const uint64_t now = now_ms_safe();

    if (frame->packet_type == D3IIU_PKT_BEACON) {
        int slot = -1;
        for (int i = 0; i < UDS_HLE_MAX_BEACONS; i++) {
            if (g.beacons[i].active && memcmp(g.beacons[i].mac, frame->src_mac, 6) == 0) {
                slot = i;
                break;
            }
            if (!g.beacons[i].active && slot < 0) slot = i;
        }
        if (slot >= 0) {
            g.beacons[slot].active = true;
            memcpy(g.beacons[slot].mac, frame->src_mac, 6);
            g.beacons[slot].last_seen_ms = now;
            g.beacons[slot].beacon_len = frame->payload_len;
            if (frame->payload_len > 0) {
                memcpy(g.beacons[slot].beacon_data, frame->payload, frame->payload_len);
            }
        }
        return;
    }

    if (frame->packet_type == D3IIU_PKT_AUTH || frame->packet_type == D3IIU_PKT_ASSOC_RESP) {
        uint16_t nid = add_or_find_peer(frame->src_mac);
        if (g.status == UDS_STATUS_HOSTING && frame->packet_type == D3IIU_PKT_AUTH && nid != 0) {
            uint8_t ack[2] = {(uint8_t)(nid & 0xFF), (uint8_t)(nid >> 8)};
            send_frame(D3IIU_PKT_ASSOC_RESP, frame->src_mac, g.channel, ack, 2);
        } else if (g.status == UDS_STATUS_CONNECTED && frame->packet_type == D3IIU_PKT_ASSOC_RESP && frame->payload_len >= 2) {
            g.local_node_id = (uint16_t)(frame->payload[0] | ((uint16_t)frame->payload[1] << 8));
            signal_evt(g.status_event);
        }
        return;
    }

    if (frame->packet_type == D3IIU_PKT_DEAUTH) {
        for (int i = 1; i < UDS_HLE_MAX_NODES; i++) {
            if (g.nodes[i].connected && memcmp(g.nodes[i].mac, frame->src_mac, 6) == 0) {
                g.nodes[i].connected = false;
                if (g.cur_nodes > 1) g.cur_nodes--;
                signal_evt(g.status_event);
                break;
            }
        }
        return;
    }

    if (frame->packet_type == D3IIU_PKT_DATA) {
        uint16_t src_nid = add_or_find_peer(frame->src_mac);
        if (src_nid == 0) src_nid = 1;
        /* Deliver to every bound slot whose data_channel matches (or wildcard 0) */
        for (int i = 0; i < UDS_HLE_MAX_BINDS; i++) {
            bind_slot_t *b = &g.binds[i];
            if (!b->bound) continue;
            if (b->data_channel != 0 && frame->channel != 0 && b->data_channel != frame->channel) continue;
            uint32_t next = (b->r_head + 1u) % UDS_HLE_RING_CAP;
            if (next == b->r_tail) {
                b->r_tail = (b->r_tail + 1u) % UDS_HLE_RING_CAP; /* drop oldest */
            }
            rx_pkt_t *p = &b->ring[b->r_head];
            p->active = true;
            p->src_node_id = src_nid;
            p->len = frame->payload_len;
            if (frame->payload_len > 0) memcpy(p->data, frame->payload, frame->payload_len);
            b->r_head = next;
            signal_evt(b->recv_event);
        }
    }
}

void uds_hle_tick(uint64_t now_ms) {
    if (!g.initialized) return;
    if (g.status == UDS_STATUS_HOSTING && (now_ms - g.last_beacon_tx_ms >= 100u)) {
        g.last_beacon_tx_ms = now_ms;
        rebuild_host_beacon_and_send();
    }
    for (int i = 0; i < UDS_HLE_MAX_BEACONS; i++) {
        if (g.beacons[i].active && now_ms > g.beacons[i].last_seen_ms &&
            (now_ms - g.beacons[i].last_seen_ms) > 5000u) {
            g.beacons[i].active = false;
        }
    }
}

int32_t uds_hle_handle_ipc(uint32_t *cmdbuf) {
    const uint16_t cmd_id = (uint16_t)(cmdbuf[0] >> 16);

    switch (cmd_id) {
    case 0x001B: /* InitializeWithVersion */
    case 0x0001: /* InitializeDeprecated */ {
        g.initialized = true;
        g.status = UDS_STATUS_IDLE;
        g.status_event = make_evt();
        g.local_node_id = 1;
        g.cur_nodes = 1;
        memset(g.nodes, 0, sizeof(g.nodes));
        g.nodes[0].connected = true;
        g.nodes[0].node_id = 1;
        memcpy(g.nodes[0].mac, g.hooks.local_mac, 6);
        cmdbuf[0] = (uint32_t)(cmd_id << 16) | (1u << 6) | 2u; /* 1 normal + 2 translate */
        cmdbuf[1] = 0; /* Result OK */
        cmdbuf[2] = 0x00000000u; /* copy handle desc (1 handle) */
        cmdbuf[3] = g.status_event;
        return 0;
    }

    case 0x0003: /* Shutdown */ {
        if (g.status == UDS_STATUS_HOSTING || g.status == UDS_STATUS_CONNECTED) {
            send_frame(D3IIU_PKT_DEAUTH, NULL, g.channel, NULL, 0);
        }
        g.initialized = false;
        g.status = UDS_STATUS_NOT_INIT;
        cmdbuf[1] = 0;
        return 0;
    }

    case 0x0005: /* BeginHostingNetwork */
    case 0x0006: /* BeginHostingNetworkDeprecated */
    case 0x001D: /* CreateNetwork */ {
        g.status = UDS_STATUS_HOSTING;
        g.local_node_id = 1;
        g.cur_nodes = 1;
        memcpy(g.host_mac, g.hooks.local_mac, 6);
        /* Copy NetworkStruct from static buffer if provided in cmdbuf */
        const uint8_t *net_ptr = (const uint8_t *)(uintptr_t)cmdbuf[4];
        if (net_ptr) memcpy(g.network_struct, net_ptr, 0x94);
        rebuild_host_beacon_and_send();
        signal_evt(g.status_event);
        cmdbuf[1] = 0;
        return 0;
    }

    case 0x000A: /* ConnectToNetwork */
    case 0x001E: /* ConnectToNetwork (v2) */ {
        g.status = UDS_STATUS_CONNECTED;
        g.local_node_id = 2;
        g.cur_nodes = 2;
        const uint8_t *dst = g.beacons[0].active ? g.beacons[0].mac : NULL;
        if (dst) memcpy(g.host_mac, dst, 6);
        send_frame(D3IIU_PKT_AUTH, dst, g.channel, NULL, 0);
        signal_evt(g.status_event);
        cmdbuf[1] = 0;
        return 0;
    }

    case 0x000B: /* DisconnectNetwork */
    case 0x0008: /* DestroyNetwork */ {
        send_frame(D3IIU_PKT_DEAUTH, NULL, g.channel, NULL, 0);
        g.status = UDS_STATUS_IDLE;
        g.cur_nodes = 1;
        signal_evt(g.status_event);
        cmdbuf[1] = 0;
        return 0;
    }

    case 0x0010: /* SetApplicationData */ {
        uint32_t sz = cmdbuf[1];
        const uint8_t *src = (const uint8_t *)(uintptr_t)cmdbuf[3];
        if (sz > sizeof(g.app_data)) sz = sizeof(g.app_data);
        g.app_data_len = (uint8_t)sz;
        if (src && sz > 0) memcpy(g.app_data, src, sz);
        if (g.status == UDS_STATUS_HOSTING) rebuild_host_beacon_and_send();
        cmdbuf[1] = 0;
        return 0;
    }

    case 0x000D: /* RecvBeaconBroadcastData */
    case 0x000E: /* RecvBeaconBroadcastData (alt) */ {
        uint32_t out_size = cmdbuf[1];
        uint8_t *out_buf = (uint8_t *)(uintptr_t)cmdbuf[18]; /* mapped output buffer */
        uint32_t count = 0;
        uint32_t off = 0;
        if (out_buf && out_size >= 16) {
            for (int i = 0; i < UDS_HLE_MAX_BEACONS; i++) {
                if (!g.beacons[i].active) continue;
                uint32_t need = 4u + g.beacons[i].beacon_len;
                if (off + need > out_size) break;
                uint32_t blen = g.beacons[i].beacon_len;
                memcpy(out_buf + off, &blen, 4);
                memcpy(out_buf + off + 4, g.beacons[i].beacon_data, blen);
                off += need;
                count++;
            }
        }
        cmdbuf[1] = 0;
        cmdbuf[2] = count;
        return 0;
    }

    case 0x0011: /* GetConnectionStatus */ {
        /* ConnectionStatus is 12 u32 words returned directly in cmdbuf[2..13] */
        cmdbuf[1] = 0;
        cmdbuf[2] = g.status;
        cmdbuf[3] = 0; /* reason */
        cmdbuf[4] = g.local_node_id;
        cmdbuf[5] = 0; /* changed_nodes */
        uint32_t bitmask = 0;
        for (int i = 0; i < UDS_HLE_MAX_NODES; i++) {
            if (g.nodes[i].connected) bitmask |= (1u << i);
        }
        cmdbuf[6] = bitmask;
        cmdbuf[7] = g.max_nodes;
        cmdbuf[8] = g.cur_nodes;
        cmdbuf[9] = g.cur_nodes;
        for (int i = 10; i <= 13; i++) cmdbuf[i] = 0;
        return 0;
    }

    case 0x000C: /* GetNodeInformation */ {
        uint16_t nid = (uint16_t)(cmdbuf[1] & 0xFFFFu);
        cmdbuf[1] = 0;
        memset(&cmdbuf[2], 0, 40);
        for (int i = 0; i < UDS_HLE_MAX_NODES; i++) {
            if (g.nodes[i].connected && g.nodes[i].node_id == nid) {
                memcpy(&cmdbuf[2], g.nodes[i].node_info, 40);
                break;
            }
        }
        return 0;
    }

    case 0x0012: /* Bind */
    case 0x001F: /* Bind (v2) */ {
        uint32_t bind_id = cmdbuf[1];
        uint32_t net_node = cmdbuf[2] & 0xFFFFu;
        uint8_t dchan = (uint8_t)(cmdbuf[3] & 0xFFu);
        int slot = -1;
        for (int i = 0; i < UDS_HLE_MAX_BINDS; i++) {
            if (!g.binds[i].bound) { slot = i; break; }
        }
        if (slot < 0) {
            cmdbuf[1] = 0xC86113FAu; /* out of binds */
            return 0;
        }
        bind_slot_t *b = &g.binds[slot];
        memset(b, 0, sizeof(*b));
        b->bound = true;
        b->bind_node_id = bind_id ? bind_id : (uint32_t)(slot + 1);
        b->network_node_id = (uint16_t)net_node;
        b->data_channel = dchan;
        b->recv_event = make_evt();
        cmdbuf[0] = (uint32_t)(cmd_id << 16) | (1u << 6) | 2u;
        cmdbuf[1] = 0;
        cmdbuf[2] = 0x00000000u;
        cmdbuf[3] = b->recv_event;
        return 0;
    }

    case 0x0013: /* Unbind */ {
        uint32_t bind_id = cmdbuf[1];
        for (int i = 0; i < UDS_HLE_MAX_BINDS; i++) {
            if (g.binds[i].bound && g.binds[i].bind_node_id == bind_id) {
                g.binds[i].bound = false;
                break;
            }
        }
        cmdbuf[1] = 0;
        return 0;
    }

    case 0x0014: /* PullPacket */ {
        uint32_t bind_id = cmdbuf[1];
        uint32_t max_len = cmdbuf[2];
        uint8_t *dst = (uint8_t *)(uintptr_t)cmdbuf[5];
        for (int i = 0; i < UDS_HLE_MAX_BINDS; i++) {
            bind_slot_t *b = &g.binds[i];
            if (!b->bound || b->bind_node_id != bind_id) continue;
            if (b->r_head == b->r_tail) {
                cmdbuf[1] = 0;
                cmdbuf[2] = 0; /* 0 bytes available */
                cmdbuf[3] = 0;
                return 0;
            }
            rx_pkt_t *p = &b->ring[b->r_tail];
            uint32_t copy_len = p->len < max_len ? p->len : max_len;
            if (dst && copy_len > 0) memcpy(dst, p->data, copy_len);
            cmdbuf[1] = 0;
            cmdbuf[2] = copy_len;
            cmdbuf[3] = p->src_node_id;
            b->r_tail = (b->r_tail + 1u) % UDS_HLE_RING_CAP;
            return 0;
        }
        cmdbuf[1] = 0;
        cmdbuf[2] = 0;
        cmdbuf[3] = 0;
        return 0;
    }

    case 0x0015: /* GetChannel */ {
        cmdbuf[1] = 0;
        cmdbuf[2] = g.channel;
        return 0;
    }

    case 0x0017: /* SendTo */ {
        uint16_t dst_nid = (uint16_t)(cmdbuf[2] & 0xFFFFu);
        uint8_t dchan = (uint8_t)(cmdbuf[3] & 0xFFu);
        uint32_t len = cmdbuf[4];
        const uint8_t *src = (const uint8_t *)(uintptr_t)cmdbuf[7];
        if (len > D3IIU_LAN_MAX_PAYLOAD) len = D3IIU_LAN_MAX_PAYLOAD;
        const uint8_t *dst_mac = NULL;
        if (dst_nid != 0xFFFFu) {
            for (int i = 0; i < UDS_HLE_MAX_NODES; i++) {
                if (g.nodes[i].connected && g.nodes[i].node_id == dst_nid) {
                    dst_mac = g.nodes[i].mac;
                    break;
                }
            }
        }
        send_frame(D3IIU_PKT_DATA, dst_mac, dchan, src, (uint16_t)len);
        cmdbuf[1] = 0;
        return 0;
    }

    default:
        cmdbuf[1] = 0;
        return 0;
    }
}

uint32_t uds_hle_get_status(void) { return g.status; }

uint32_t uds_hle_get_beacon_count(void) {
    uint32_t c = 0;
    for (int i = 0; i < UDS_HLE_MAX_BEACONS; i++) if (g.beacons[i].active) c++;
    return c;
}

uint32_t uds_hle_get_node_count(void) { return g.cur_nodes; }
