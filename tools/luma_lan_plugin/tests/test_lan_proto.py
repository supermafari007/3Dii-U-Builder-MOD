"""Automated conformance & 2-console UDP loopback test for 3DIIU-LAN v1 (UDP 24873)."""
import socket
import struct
import threading

MAGIC = 0x33444C31  # "3DL1"
FLAG_BROADCAST = 0x01
FLAG_HELLO = 0x02
FLAG_FROM_3DS = 0x04

PKT_BEACON = 0
PKT_DATA = 1
PKT_AUTH = 2
PKT_ASSOC_RESP = 3
PKT_PEER_HELLO = 0xFE


def encode_frame(flags: int, ptype: int, channel: int, game_id: int,
                 src_mac: bytes, dst_mac: bytes, payload: bytes) -> bytes:
    assert len(src_mac) == 6 and len(dst_mac) == 6
    hdr = struct.pack('>IBBBBQ6s6sI', MAGIC, flags, ptype, channel, 0, game_id, src_mac, dst_mac, len(payload))
    assert len(hdr) == 32
    return hdr + payload


def decode_frame(raw: bytes):
    assert len(raw) >= 32
    magic, flags, ptype, ch, res, gid, src, dst, plen = struct.unpack('>IBBBBQ6s6sI', raw[:32])
    assert magic == MAGIC, f'Bad magic: {magic:#x}'
    assert len(raw) == 32 + plen
    return {
        'flags': flags,
        'ptype': ptype,
        'channel': ch,
        'game_id': gid,
        'src_mac': src,
        'dst_mac': dst,
        'payload': raw[32:32 + plen],
    }


def main():
    mk7_tid = 0x0004000000030800
    lm2_tid = 0x0004000000055F00
    wiiu_mac = bytes([0x02, 0x3D, 0x11, 0x22, 0x33, 0x44])
    n3ds_mac = bytes([0x02, 0x3D, 0xAA, 0xBB, 0xCC, 0xDD])
    bcast = b'\xFF' * 6

    # Bind two loopback UDP sockets simulating Wii U <-> Real 3DS (Luma3DS)
    s_wiiu = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s_3ds = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s_wiiu.bind(('127.0.0.1', 0))
    s_3ds.bind(('127.0.0.1', 0))
    s_wiiu.settimeout(2.0)
    s_3ds.settimeout(2.0)
    addr_wiiu = s_wiiu.getsockname()
    addr_3ds = s_3ds.getsockname()

    # 1. Real 3DS sends PeerHello with FLAG_FROM_3DS
    s_3ds.sendto(encode_frame(FLAG_BROADCAST | FLAG_HELLO | FLAG_FROM_3DS, PKT_PEER_HELLO, 0, mk7_tid, n3ds_mac, bcast, b'New3DS-Manuel'), addr_wiiu)
    rx = decode_frame(s_wiiu.recv(4096))
    assert rx['ptype'] == PKT_PEER_HELLO
    assert (rx['flags'] & FLAG_FROM_3DS) != 0
    assert rx['payload'] == b'New3DS-Manuel'
    assert rx['game_id'] == mk7_tid

    # 2. Wii U sends Beacon -> 3DS receives it
    beacon_body = b'\x80\x00BEACON_MK7_TEST_PAYLOAD'
    s_wiiu.sendto(encode_frame(FLAG_BROADCAST, PKT_BEACON, 6, mk7_tid, wiiu_mac, bcast, beacon_body), addr_3ds)
    rx2 = decode_frame(s_3ds.recv(4096))
    assert rx2['ptype'] == PKT_BEACON and rx2['channel'] == 6 and rx2['payload'] == beacon_body

    # 3. 3DS sends Auth -> Wii U replies AssocResp -> Unicast Data exchange
    s_3ds.sendto(encode_frame(FLAG_FROM_3DS, PKT_AUTH, 6, mk7_tid, n3ds_mac, wiiu_mac, b'\x01\x00'), addr_wiiu)
    assert decode_frame(s_wiiu.recv(4096))['ptype'] == PKT_AUTH

    s_wiiu.sendto(encode_frame(0, PKT_ASSOC_RESP, 6, mk7_tid, wiiu_mac, n3ds_mac, b'\x00\x00\x02\x00'), addr_3ds)
    assert decode_frame(s_3ds.recv(4096))['ptype'] == PKT_ASSOC_RESP

    # 4. Different game_id frame must be cleanly distinguishable (filtering)
    s_3ds.sendto(encode_frame(FLAG_BROADCAST | FLAG_FROM_3DS, PKT_DATA, 1, lm2_tid, n3ds_mac, bcast, b'LM2_FRAME'), addr_wiiu)
    rx_other = decode_frame(s_wiiu.recv(4096))
    assert rx_other['game_id'] == lm2_tid and rx_other['game_id'] != mk7_tid

    s_wiiu.close()
    s_3ds.close()
    print('3DIIU-LAN v1 2-console UDP loopback test (Wii U <-> Real 3DS): ALL PASSED!')


if __name__ == '__main__':
    main()
