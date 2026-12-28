"""Mario Kart 7 Pretendo 3DS identity & Friend Code provisioning.

Generates a unique, random 3DS NEX password per build, derives the console's genuine ECDSA device
certificate from the user's Wii U otp.bin (or uses a 3DS LocalFriendCodeSeed_B if present in
system_archives), registers a brand-new 3DS NEX account + Friend Code on Pretendo Network via NASC
and Friends PRUDP v0 LoginEx, and packs content/mk7_online_id.bin (512 bytes) for runtime use.
If the build PC is offline, packs the fresh credentials with pid=0 so the Wii U runtime completes
registration automatically on first online login.
"""
from __future__ import annotations
import base64
import datetime
import hashlib
import hmac
import json
import os
import secrets
import socket
import string
import struct
import urllib.parse
import urllib.request

MK7_MIN_UPDATE_VERSION = 3072  # Mario Kart 7 Update v1.2 (e.g. 3088/3104/3152 across regions)
BLOB_MAGIC = b'MK7OID01'
BLOB_SIZE = 0x200

# NIST / SEC 2 sect233r1 parameters: GF(2^233) with f(x) = x^233 + x^74 + 1
_POLY = (1 << 233) | (1 << 74) | 1
_GX = 0x0FAC9DFCBAC8313BB2139F1BB755FEF65BC391F8B36F8F8EB7371FD558B
_GY = 0x1006A08A41903350678E58528BEBF8A0BEFF867A7CA36716F7E01F81052
_ORDER = 0x1000000000000000000000000000013E974E72F8A6922031D2603CFE0D7
_WIIU_CA_DER = base64.b64decode(
    'MFIwEAYHKoZIzj0CAQYFK4EEABsDPgAEAP1WBBgs8XUJIQDDCK5IOZEbb5+h1TqV'
    'rwgzSUcrAAFxMWm1kf/TDL9z2nZkuo0N+VtNEQREZDXA7aQv'
)


def _gf_reduce(a: int) -> int:
    while a.bit_length() > 233:
        a ^= _POLY << (a.bit_length() - 234)
    return a


def _gf_mul(a: int, b: int) -> int:
    r = 0
    while b:
        if b & 1:
            r ^= a
        b >>= 1
        a <<= 1
        if a & (1 << 233):
            a ^= _POLY
    return r


def _gf_inv(a: int) -> int:
    u, v, g1, g2 = a, _POLY, 1, 0
    while u != 1:
        j = u.bit_length() - v.bit_length()
        if j < 0:
            u, v, g1, g2, j = v, u, g2, g1, -j
        u ^= v << j
        g1 ^= g2 << j
    return _gf_reduce(g1)


def _ec_add(p, q):
    if p is None:
        return q
    if q is None:
        return p
    x1, y1 = p
    x2, y2 = q
    if x1 == x2:
        if y1 != y2 or x1 == 0:
            return None
        lam = x1 ^ _gf_mul(y1, _gf_inv(x1))
        x3 = _gf_mul(lam, lam) ^ lam ^ 1
        y3 = _gf_mul(x1, x1) ^ _gf_mul(lam ^ 1, x3)
        return (x3, y3)
    lam = _gf_mul(y1 ^ y2, _gf_inv(x1 ^ x2))
    x3 = _gf_mul(lam, lam) ^ lam ^ x1 ^ x2 ^ 1
    y3 = _gf_mul(lam, x1 ^ x3) ^ x3 ^ y1
    return (x3, y3)


def _ec_mul(k: int, p):
    r, q = None, p
    while k:
        if k & 1:
            r = _ec_add(r, q)
        q = _ec_add(q, q)
        k >>= 1
    return r


def fc_from_pid(pid: int) -> int:
    if not pid:
        return 0
    chk = hashlib.sha1(struct.pack('<I', pid & 0xFFFFFFFF)).digest()[0] >> 1
    return (chk << 32) | (pid & 0xFFFFFFFF)


def format_fc(fc: int) -> str:
    if not fc:
        return 'Pendiente (1er inicio online)'
    s = f'{fc:012d}'
    return f'{s[:4]}-{s[4:8]}-{s[8:12]}'


def nasc_b64encode(data: str | bytes) -> str:
    raw = data.encode('utf-8') if isinstance(data, str) else data
    return base64.b64encode(raw).decode('ascii').replace('+', '.').replace('/', '-').replace('=', '*')


def nasc_b64decode(text: str) -> bytes:
    padded = text.replace('.', '+').replace('-', '/').replace('*', '=')
    padded += '=' * (-len(padded) % 4)
    return base64.b64decode(padded)


def derive_device_credentials(otp_path: str, archives_dir: str | None = None) -> tuple[bytes, str, str]:
    """Return (fcdcert_bytes, serial_csnum, mac_hex12) from LocalFriendCodeSeed_B or Wii U otp.bin."""
    if archives_dir:
        lfcs_path = os.path.join(archives_dir, 'LocalFriendCodeSeed_B')
        if os.path.isfile(lfcs_path) and os.path.getsize(lfcs_path) == 0x110:
            lfcs = open(lfcs_path, 'rb').read()
            h = hashlib.sha256(lfcs).digest()
            num = int.from_bytes(h[:4], 'big') % 100000000
            serial = f'CW{num:08d}'
            mac = '40f407' + h[4:7].hex()
            return lfcs, serial, mac

    otp = open(otp_path, 'rb').read()
    if len(otp) != 1024:
        raise ValueError('otp.bin debe medir exactamente 1024 bytes.')
    sig = otp[0xA3 * 4:0xA3 * 4 + 0x3C]
    ca_val = struct.unpack_from('>I', otp, 0xA1 * 4)[0]
    ms_val = struct.unpack_from('>I', otp, 0xA0 * 4)[0]
    ng_id = struct.unpack_from('>I', otp, 0x87 * 4)[0]
    priv_int = int.from_bytes(otp[0x88 * 4:0x88 * 4 + 0x1E], 'big')
    if priv_int == 0:
        raise ValueError('otp.bin no contiene clave privada ECC del dispositivo.')

    px, py = _ec_mul(priv_int, (_GX, _GY))
    cert = bytearray(0x180)
    struct.pack_into('>I', cert, 0x00, 0x00010005)  # ECDSA-SHA256
    cert[0x04:0x40] = sig
    subj = f'Root-CA{ca_val:08x}-MS{ms_val:08x}'.encode('ascii')
    cert[0x80:0x80 + len(subj)] = subj
    struct.pack_into('>I', cert, 0xC0, 2)
    ng_name = f'NG{ng_id:08x}'.encode('ascii')
    cert[0xC4:0xC4 + len(ng_name)] = ng_name
    cert[0x104:0x108] = otp[0xA2 * 4:0xA2 * 4 + 4]
    cert[0x108:0x144] = px.to_bytes(0x1E, 'big') + py.to_bytes(0x1E, 'big')

    # Verify ECDSA signature locally against Nintendo's MS00000012 public key
    pt_idx = _WIIU_CA_DER.index(b'\x00\x04') + 2
    qx = int.from_bytes(_WIIU_CA_DER[pt_idx:pt_idx + 30], 'big')
    qy = int.from_bytes(_WIIU_CA_DER[pt_idx + 30:pt_idx + 60], 'big')
    e = (int.from_bytes(hashlib.sha256(cert[0x80:]).digest(), 'big') >> 23) % _ORDER
    r = int.from_bytes(sig[:30], 'big')
    s = int.from_bytes(sig[30:], 'big')
    w = pow(s, -1, _ORDER)
    v = _ec_add(_ec_mul((e * w) % _ORDER, (_GX, _GY)), _ec_mul((r * w) % _ORDER, (qx, qy)))
    if not v or (v[0] % _ORDER) != r:
        raise ValueError('La firma ECDSA del certificado en otp.bin no es válida.')

    # Deterministic 3DS-format serial ('C' prefix -> 'ctr' model) & Nintendo OUI MAC tied to ng_id
    serial = f'CW{ng_id % 100000000:08d}'
    mac = f'40f407{ng_id & 0xFFFFFF:06x}'
    return bytes(cert), serial, mac


class _RC4:
    def __init__(self, key: bytes):
        s = list(range(256))
        j = 0
        for i in range(256):
            j = (j + s[i] + key[i % len(key)]) & 0xFF
            s[i], s[j] = s[j], s[i]
        self._s, self._i, self._j = s, 0, 0

    def crypt(self, data: bytes) -> bytes:
        s, i, j = self._s, self._i, self._j
        out = bytearray(len(data))
        for idx, b in enumerate(data):
            i = (i + 1) & 0xFF
            j = (j + s[i]) & 0xFF
            s[i], s[j] = s[j], s[i]
            out[idx] = b ^ s[(s[i] + s[j]) & 0xFF]
        self._i, self._j = i, j
        return bytes(out)


def _prudp_v0_checksum(data: bytes, access_key: bytes) -> int:
    n_words = len(data) // 4
    temp = sum(struct.unpack_from(f'<{n_words}I', data)) & 0xFFFFFFFF if n_words else 0
    total = sum(access_key) + sum(data[n_words * 4:]) + sum(struct.pack('<I', temp))
    return total & 0xFF


def _prudp_v0_encode(src: int, dst: int, ptype: int, flags: int, session_id: int,
                     sig: bytes, packet_id: int, options: bytes, payload: bytes, access_key: bytes) -> bytes:
    hdr = struct.pack('<BBHB4sH', src, dst, ptype | (flags << 4), session_id, sig, packet_id)
    body = hdr + options + payload
    return body + struct.pack('<B', _prudp_v0_checksum(body, access_key))


def _prudp_v0_decode_all(raw: bytes, access_key: bytes) -> list[dict]:
    out = []
    pos = 0
    while pos < len(raw):
        start = pos
        if len(raw) - pos < 11:
            break
        src, dst, tf, sid = struct.unpack_from('<BBHB', raw, pos)
        sig = raw[pos + 5:pos + 9]
        pid = struct.unpack_from('<H', raw, pos + 9)[0]
        pos += 11
        ptype = tf & 0xF
        flags = tf >> 4
        conn_sig = b''
        frag_id = 0
        if ptype in (0, 1):  # SYN, CONNECT
            conn_sig = raw[pos:pos + 4]
            pos += 4
        elif ptype == 2:  # DATA
            frag_id = raw[pos]
            pos += 1
        if flags & 0x8:  # FLAG_HAS_SIZE
            plen = struct.unpack_from('<H', raw, pos)[0]
            pos += 2
        else:
            plen = len(raw) - pos - 1
        payload = raw[pos:pos + plen]
        pos += plen
        chk = raw[pos]
        pos += 1
        if _prudp_v0_checksum(raw[start:pos - 1], access_key) != chk:
            raise ValueError('PRUDP v0 checksum mismatch')
        out.append({
            'src': src, 'dst': dst, 'type': ptype, 'flags': flags,
            'session_id': sid, 'sig': sig, 'packet_id': pid,
            'conn_sig': conn_sig, 'frag_id': frag_id, 'payload': payload,
        })
    return out


def _prudp_data_sig(payload: bytes, access_key: bytes) -> bytes:
    if not payload:
        return struct.pack('<I', 0x12345678)
    key = hashlib.md5(access_key).digest()
    return hmac.digest(key, payload, hashlib.md5)[:4]


def _nex_string(s: str) -> bytes:
    b = s.encode('utf-8') + b'\x00'
    return struct.pack('<H', len(b)) + b


def _prudp_call_rmc(host: str, port: int, dst_ep: int, session_key: bytes,
                    conn_payload: bytes, rmc_inner: bytes, timeout: float = 5.0) -> bytes:
    """Run a single PRUDP v0 handshake + reliable RMC call and return the decrypted RMC response."""
    access_key = b'ridfebb9'
    src_ep = 0xAF
    local_sid = secrets.randbelow(254) + 1
    rc4_enc = _RC4(session_key)
    rc4_dec = _RC4(session_key)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(timeout)
    try:
        resolved_ip = socket.gethostbyname(host)
        addr = (resolved_ip, port)
        client_conn_sig = hashlib.md5(socket.inet_aton(resolved_ip) + struct.pack('>H', port)).digest()[3::-1]

        # 1. SYN (type=0, flags=FLAG_NEED_ACK=0x4)
        syn_pkt = _prudp_v0_encode(src_ep, dst_ep, 0, 0x4, 0, bytes(4), 0, bytes(4), b'', access_key)
        remote_sig = None
        for _ in range(3):
            sock.sendto(syn_pkt, addr)
            try:
                raw, _ = sock.recvfrom(2048)
                for p in _prudp_v0_decode_all(raw, access_key):
                    if p['type'] == 0 and (p['flags'] & 0x1):
                        remote_sig = p['conn_sig']
                        break
                if remote_sig is not None:
                    break
            except socket.timeout:
                continue
        if remote_sig is None:
            raise TimeoutError('Sin respuesta SYN/ACK del servidor Friends de Pretendo')

        # 2. CONNECT (type=1, flags=FLAG_RELIABLE(0x2)|FLAG_NEED_ACK(0x4)|FLAG_HAS_SIZE(0x8)=0xE, seq=1)
        conn_opts = client_conn_sig + struct.pack('<H', len(conn_payload))
        conn_pkt = _prudp_v0_encode(src_ep, dst_ep, 1, 0xE, local_sid, remote_sig, 1, conn_opts, conn_payload, access_key)
        got_conn = False
        for _ in range(3):
            sock.sendto(conn_pkt, addr)
            try:
                raw, _ = sock.recvfrom(2048)
                for p in _prudp_v0_decode_all(raw, access_key):
                    if p['type'] == 1 and (p['flags'] & 0x1):
                        got_conn = True
                        break
                if got_conn:
                    break
            except socket.timeout:
                continue
        if not got_conn:
            raise TimeoutError('Sin respuesta CONNECT/ACK del servidor Friends de Pretendo')

        # 3. DATA (type=2, flags=0xE, seq=2)
        rmc_msg = struct.pack('<I', len(rmc_inner)) + rmc_inner
        enc_payload = rc4_enc.crypt(rmc_msg)
        dsig = _prudp_data_sig(enc_payload, access_key)
        data_opts = struct.pack('<BH', 0, len(enc_payload))
        data_pkt = _prudp_v0_encode(src_ep, dst_ep, 2, 0xE, local_sid, dsig, 2, data_opts, enc_payload, access_key)

        rebuilt = bytearray()
        for _ in range(8):
            if not rebuilt:
                sock.sendto(data_pkt, addr)
            raw, _ = sock.recvfrom(4096)
            for p in _prudp_v0_decode_all(raw, access_key):
                if p['type'] == 2 and not (p['flags'] & 0x1):
                    if p['flags'] & 0x4:  # FLAG_NEED_ACK
                        ack = _prudp_v0_encode(src_ep, dst_ep, 2, 0x1, local_sid, remote_sig,
                                               p['packet_id'], struct.pack('<B', p['frag_id']), b'', access_key)
                        sock.sendto(ack, addr)
                    rebuilt.extend(rc4_dec.crypt(p['payload']))
                    if p['frag_id'] == 0 and len(rebuilt) >= 14:
                        disc = _prudp_v0_encode(src_ep, dst_ep, 3, 0x6, local_sid, remote_sig, 3, b'', b'', access_key)
                        sock.sendto(disc, addr)
                        return bytes(rebuilt)
        raise TimeoutError('Sin respuesta RMC del servidor Friends de Pretendo')
    finally:
        sock.close()


# Precomputed MD5^(65000 + 100)('MMQea3n!fsik') Kerberos key for NEX guest account (PID=100)
_GUEST_KERBEROS_KEY = bytes.fromhex('9ef318f0a170fb46aab595bf9644f9e1')


def _register_via_friends_prudp(auth_host: str, auth_port: int, passwd: str, nasc_token_b64: str) -> tuple[int, str]:
    """Authenticate as NEX 'guest' on Friends Auth, hop to Friends Secure, and run NintendoCreateAccount (0x19:0x1B)."""
    # Step 1: Authentication::Login("guest") (proto=0x0A, method=1)
    rmc_auth = struct.pack('<BII', 0x0A | 0x80, 1, 1) + _nex_string('guest')
    resp1 = _prudp_call_rmc(auth_host, auth_port, 0xA1, b'CD&ML', b'', rmc_auth)
    if len(resp1) < 28 or (resp1[4] & 0x7F) != 0x0A or resp1[5] != 1:
        raise RuntimeError('Friends Auth Login("guest") falló')
    _, _, _, _, _, res1, guest_pid, tlen = struct.unpack_from('<IBBIIIII', resp1, 0)
    if (res1 & 0x80000000) or 26 + tlen + 2 > len(resp1):
        raise RuntimeError(f'Friends Auth rechazó guest: 0x{res1:08X}')
    pos = 26
    ticket_enc = resp1[pos:pos + tlen]
    pos += tlen
    slen = struct.unpack_from('<H', resp1, pos)[0]
    pos += 2
    station_str = resp1[pos:pos + slen - 1].decode('ascii', 'replace')

    gkey = _GUEST_KERBEROS_KEY
    if guest_pid != 100:
        gkey = b'MMQea3n!fsik'
        for _ in range(65000 + (guest_pid % 1024)):
            gkey = hashlib.md5(gkey).digest()
    if hmac.digest(gkey, ticket_enc[:-16], hashlib.md5) != ticket_enc[-16:]:
        raise RuntimeError('Ticket Kerberos de guest inválido')
    tdec = _RC4(gkey).crypt(ticket_enc[:-16])
    session_key = tdec[:16]
    _, int_len = struct.unpack_from('<II', tdec, 16)
    internal_ticket = tdec[24:24 + int_len]

    st_body = station_str.split(':/', 1)[1] if ':/' in station_str else station_str
    st_fields = dict(kv.split('=', 1) for kv in st_body.split(';') if '=' in kv)
    sec_host = st_fields.get('address', auth_host)
    if sec_host in ('', '0.0.0.1'):
        sec_host = auth_host
    sec_port = int(st_fields.get('port', str(auth_port + 1)))
    sec_cid = int(st_fields.get('CID', '1'))
    sec_sid = int(st_fields.get('sid', '1'))
    sec_stream = int(st_fields.get('stream', '10'))
    sec_dst = ((sec_stream & 0xF) << 4) | (sec_sid & 0xF)

    sub = struct.pack('<III', guest_pid, sec_cid, secrets.randbits(32))
    enc_sub = _RC4(session_key).crypt(sub)
    kerb_sub = enc_sub + hmac.digest(session_key, enc_sub, hashlib.md5)
    conn_req = struct.pack('<I', len(internal_ticket)) + internal_ticket + struct.pack('<I', len(kerb_sub)) + kerb_sub

    # Step 2: AccountManagement::NintendoCreateAccount (proto=0x19, method=0x1B)
    aei = struct.pack('<QI', 0, 0) + _nex_string(nasc_token_b64)
    holder = _nex_string('AccountExtraInfo') + struct.pack('<II', len(aei) + 4, len(aei)) + aei
    rmc_params = _nex_string('') + _nex_string(passwd) + struct.pack('<I', 0) + _nex_string('') + holder
    rmc_create = struct.pack('<BII', 0x19 | 0x80, 1, 0x1B) + rmc_params
    resp2 = _prudp_call_rmc(sec_host, sec_port, sec_dst, session_key, conn_req, rmc_create)
    if len(resp2) < 20 or (resp2[4] & 0x7F) != 0x19 or resp2[5] != 1:
        err_c = struct.unpack_from('<I', resp2, 6)[0] if len(resp2) >= 10 else 0
        raise RuntimeError(f'NintendoCreateAccount devolvió error 0x{err_c:08X}')
    new_pid, hlen = struct.unpack_from('<IH', resp2, 14)
    ret_hmac = resp2[20:20 + max(0, hlen - 1)].decode('ascii', 'replace') if hlen > 1 else ''
    return new_pid, ret_hmac


def _random_nasc_password(used_passwords: set[str]) -> str:
    alphabet = string.digits + string.ascii_uppercase + string.ascii_lowercase
    while True:
        pw = ''.join(secrets.choice(alphabet) for _ in range(16))
        if pw not in used_passwords:
            return pw


def provision_mk7_identity(otp_path: str, archives_dir: str | None = None, work_dir: str | None = None) -> dict:
    """Create a brand-new random 3DS NEX account on Pretendo (or offline-pending seed if no internet)."""
    cert, serial, mac = derive_device_credentials(otp_path, archives_dir)
    reg_path = os.path.join(work_dir, 'mk7_friend_codes.json') if work_dir else ''
    reg = {}
    if reg_path and os.path.isfile(reg_path):
        try:
            with open(reg_path, encoding='utf-8') as f:
                reg = json.load(f)
        except (OSError, ValueError):
            reg = {}
    used_pws = set(reg.get('used_passwords', []))
    used_pids = set(reg.get('used_pids', []))
    used_fcs = set(reg.get('used_fcs', []))

    passwd = _random_nasc_password(used_pws)
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime('%y%m%d%H%M%S')
    devname = '3DiiU'.encode('utf-16-le')

    form_plain = {
        'action': 'LOGIN',
        'gameid': '00003200',
        'sdkver': '000000',
        'titleid': '0004013000003202',
        'gamecd': '----',
        'gamever': '0014',
        'mediatype': '0',
        'makercd': '00',
        'unitcd': '2',
        'macadr': mac,
        'bssid': mac,
        'apinfo': '01:0000000000',
        'fcdcert': cert,
        'devname': devname,
        'servertype': 'L1',
        'fpdver': '0010',
        'devtime': now_str,
        'lang': '01',
        'region': '02',
        'csnum': serial,
        'passwd': passwd,
        'ingamesn': devname,
    }
    encoded_body = '&'.join(f'{k}={nasc_b64encode(v)}' for k, v in form_plain.items()).encode('ascii')

    pid = 0
    fc = 0
    uidhmac = ''
    note = 'pendiente (sin conexión al compilar; se registrará en el 1er inicio online)'
    try:
        req = urllib.request.Request(
            'https://nasc.pretendo.cc/ac',
            data=encoded_body,
            headers={
                'Host': 'nasc.pretendo.cc',
                'User-Agent': 'CTR FPD/0010',
                'X-GameId': '00003200',
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            method='POST',
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw_text = resp.read().decode('ascii', 'replace')
        parsed = dict(urllib.parse.parse_qsl(raw_text))
        ret_cd = nasc_b64decode(parsed.get('returncd', '')).decode('ascii', 'replace') if 'returncd' in parsed else 'null'
        if ret_cd == '001' and 'locator' in parsed and 'token' in parsed:
            locator = nasc_b64decode(parsed['locator']).decode('ascii')
            host, port_s = locator.rsplit(':', 1)
            token_nasc_b64 = parsed['token']
            pid, server_hmac = _register_via_friends_prudp(host, int(port_s), passwd, token_nasc_b64)
            if pid:
                fc = fc_from_pid(pid)
                uidhmac = server_hmac or hmac.new(passwd.encode('ascii'), struct.pack('<I', pid), hashlib.md5).hexdigest()
                note = 'registrado en Pretendo 3DS'
        else:
            note = f'NASC respondió returncd={ret_cd} (se reintentará en consola)'
    except Exception as e:
        note = f'modo sin red al compilar ({e}); se registrará al conectar en la Wii U'

    used_pws.add(passwd)
    if pid:
        used_pids.add(pid)
        used_fcs.add(fc)
    if reg_path:
        os.makedirs(os.path.dirname(reg_path), exist_ok=True)
        with open(reg_path, 'w', encoding='utf-8') as f:
            json.dump({
                'used_pids': sorted(used_pids),
                'used_fcs': sorted(used_fcs),
                'used_passwords': sorted(used_pws),
            }, f, indent=2)

    return {
        'pid': pid,
        'fc': fc,
        'fc_str': format_fc(fc),
        'passwd': passwd,
        'uidhmac': uidhmac,
        'serial': serial,
        'mac': mac,
        'cert': cert,
        'note': note,
    }


def write_identity_blob(path: str, ident: dict) -> None:
    buf = bytearray(BLOB_SIZE)
    buf[0x00:0x08] = BLOB_MAGIC
    struct.pack_into('<I', buf, 0x08, ident['pid'] & 0xFFFFFFFF)
    struct.pack_into('<Q', buf, 0x0C, ident['fc'] & 0xFFFFFFFFFFFFFFFF)
    pw_b = ident['passwd'].encode('ascii')[:19]
    buf[0x14:0x14 + len(pw_b)] = pw_b
    hm_b = ident['uidhmac'].encode('ascii')[:35]
    buf[0x28:0x28 + len(hm_b)] = hm_b
    sn_b = ident['serial'].encode('ascii')[:19]
    buf[0x4C:0x4C + len(sn_b)] = sn_b
    mc_b = ident['mac'].encode('ascii')[:15]
    buf[0x60:0x60 + len(mc_b)] = mc_b
    cert = ident['cert']
    if len(cert) > 0x180:
        raise ValueError('fcdcert demasiado grande')
    struct.pack_into('<H', buf, 0x70, len(cert))
    buf[0x80:0x80 + len(cert)] = cert
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(buf)
