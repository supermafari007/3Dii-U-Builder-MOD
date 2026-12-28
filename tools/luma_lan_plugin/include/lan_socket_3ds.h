#pragma once
#include "lan_proto.h"
#include <stdbool.h>

#define D3IIU_MAX_PEERS 16

typedef struct {
    uint8_t  mac[6];
    uint32_t ipv4_be;
    char     nickname[32];
    bool     from_3ds;
    uint64_t last_seen_ms;
} d3iiu_peer_t;

typedef void (*d3iiu_rx_cb_t)(const d3iiu_lan_frame_t *frame, uint32_t from_ipv4_be);

bool d3iiu_soc_init(uint64_t game_id, const char *nickname, const uint8_t local_mac[6], d3iiu_rx_cb_t cb);
void d3iiu_soc_shutdown(void);
void d3iiu_soc_poll(uint64_t now_ms);
bool d3iiu_soc_send(uint8_t pkt_type, uint8_t channel, const uint8_t dst_mac[6],
                    bool broadcast, const uint8_t *payload, uint32_t payload_len);
int  d3iiu_soc_peer_count(void);
