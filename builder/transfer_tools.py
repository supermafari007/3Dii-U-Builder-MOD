"""Wii U Transfer Tools integration for 3Dii-U Builder MOD.

Includes:
- Native NFSA TCP/UDP server (ports 7331/7332) compatible with WiiU_Transfer.wuhb (Modo Red)
- Background installer of WiiU_Transfer.wuhb + WiiU_Transfer_Updater.wps to Wii U SD card
- Compiled WUP package scanner
- USB & SD drive detection and chunked copy to /install
- Android device detection (ADB + Windows MTP Shell + manual folder) and copy to /install
"""
from __future__ import annotations
import ctypes
import html
import http.server
import io
import json
import os
import shutil
import time
import socket
import struct
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable, Optional

WIN = os.name == 'nt'
NO_WINDOW = 0x08000000 if WIN else 0

REPO_LATEST_API = 'https://api.github.com/repos/supermafari007/WiiU-Transfer-Tools/releases/latest'
VERSION_JSON_URL = 'https://raw.githubusercontent.com/supermafari007/WiiU-Transfer-Tools/main/version.json'
DEFAULT_TT_VERSION = '2.0.5'
WUHB_URL = f'https://github.com/supermafari007/WiiU-Transfer-Tools/releases/download/v{DEFAULT_TT_VERSION}/WiiU_Transfer.wuhb'
WPS_URL = f'https://github.com/supermafari007/WiiU-Transfer-Tools/releases/download/v{DEFAULT_TT_VERSION}/WiiU_Transfer_Updater.wps'
ANDROID_APK_URL = f'https://github.com/supermafari007/WiiU-Transfer-Tools/releases/download/v{DEFAULT_TT_VERSION}/WiiU_Transfer_Tools_Android.apk'

_LATEST_CACHE = {
    'version': DEFAULT_TT_VERSION,
    'wuhb_url': WUHB_URL,
    'wps_url': WPS_URL,
    'apk_url': ANDROID_APK_URL,
}


def fetch_latest_release(timeout: int = 8) -> dict:
    """Auto-detect the newest Wii U Transfer Tools release (.wuhb, .wps, .apk) from GitHub Releases API or version.json."""
    info = dict(_LATEST_CACHE)
    # 1. Try GitHub Releases latest API (finds exact asset URLs for wuhb, wps, apk)
    try:
        req = urllib.request.Request(
            REPO_LATEST_API,
            headers={'User-Agent': '3DiiU-Builder', 'Accept': 'application/vnd.github+json'},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode('utf-8', errors='replace'))
        tag = (data.get('tag_name') or '').lstrip('vV').strip()
        if tag:
            info['version'] = tag
            info['wuhb_url'] = f'https://github.com/supermafari007/WiiU-Transfer-Tools/releases/download/v{tag}/WiiU_Transfer.wuhb'
            info['wps_url'] = f'https://github.com/supermafari007/WiiU-Transfer-Tools/releases/download/v{tag}/WiiU_Transfer_Updater.wps'
            info['apk_url'] = f'https://github.com/supermafari007/WiiU-Transfer-Tools/releases/download/v{tag}/WiiU_Transfer_Tools_Android.apk'
        for asset in data.get('assets') or []:
            name = (asset.get('name') or '').lower()
            dl = asset.get('browser_download_url') or ''
            if not dl:
                continue
            if name.endswith('.wuhb'):
                info['wuhb_url'] = dl
            elif name.endswith('.wps'):
                info['wps_url'] = dl
            elif name.endswith('.apk'):
                info['apk_url'] = dl
        _LATEST_CACHE.update(info)
        return dict(_LATEST_CACHE)
    except Exception:
        pass
    # 2. Fallback to raw version.json
    try:
        req = urllib.request.Request(VERSION_JSON_URL, headers={'User-Agent': '3DiiU-Builder'})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode('utf-8', errors='replace'))
        ver = (data.get('version') or '').lstrip('vV').strip()
        if ver:
            info['version'] = ver
            info['wps_url'] = f'https://github.com/supermafari007/WiiU-Transfer-Tools/releases/download/v{ver}/WiiU_Transfer_Updater.wps'
        if data.get('wiiu_wuhb_url'):
            info['wuhb_url'] = data['wiiu_wuhb_url']
        if data.get('android_apk_url'):
            info['apk_url'] = data['android_apk_url']
        _LATEST_CACHE.update(info)
    except Exception:
        pass
    return dict(_LATEST_CACHE)


def ensure_qr_for_url(url: str, cache_dir: str) -> str:
    """Generate/cache a crisp 600x600 QR PNG for the given APK URL if newer than bundled."""
    if not url or not cache_dir:
        return ''
    os.makedirs(cache_dir, exist_ok=True)
    safe_tag = ''.join(c for c in url.rsplit('/', 2)[-2] if c.isalnum() or c in '._-') or 'latest'
    out = os.path.join(cache_dir, f'qr_android_{safe_tag}.png')
    if os.path.isfile(out) and os.path.getsize(out) > 200:
        return out
    try:
        api = 'https://api.qrserver.com/v1/create-qr-code/?size=600x600&ecc=M&margin=20&format=png&data=' + urllib.parse.quote(url, safe='')
        req = urllib.request.Request(api, headers={'User-Agent': '3DiiU-Builder'})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = r.read()
        if data[:8] == b'\x89PNG\r\n\x1a\n':
            part = out + '.part'
            with open(part, 'wb') as f:
                f.write(data)
            os.replace(part, out)
            return out
    except Exception:
        pass
    return ''

MAGIC = b'NFSA'
VERSION = 1
CMD_LIST = 0x01
CMD_STAT = 0x02
CMD_READ = 0x03
CMD_CLOSE = 0x04
CMD_PING = 0x05
CMD_STREAM = 0x06

STATUS_OK = 0
STATUS_ERR_BAD = 1
STATUS_ERR_NF = 2
STATUS_ERR_IO = 3

TCP_PORT = 7331
UDP_DISCOVERY_PORT = 7332
MAX_READ_CHUNK = 2 * 1024 * 1024


def get_local_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(('8.8.8.8', 80))
        return sock.getsockname()[0] or '127.0.0.1'
    except OSError:
        return '127.0.0.1'
    finally:
        sock.close()


def format_bytes(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f'{num_bytes} B'
    kb = num_bytes / 1024.0
    if kb < 1024.0:
        return f'{kb:.1f} KB'
    mb = kb / 1024.0
    if mb < 1024.0:
        return f'{mb:.1f} MB'
    return f'{mb / 1024.0:.2f} GB'


def _read_tmd_title_id(tmd_path: Path) -> str:
    try:
        with open(tmd_path, 'rb') as f:
            f.seek(0x18C)
            raw = f.read(8)
        if len(raw) == 8:
            return f'{struct.unpack(">Q", raw)[0]:016X}'
    except OSError:
        pass
    return ''


def _scan_dir_entry(entry: Path) -> Optional[dict]:
    if not entry.is_dir():
        return None
    files = []
    total_size = 0
    has_tmd = False
    wup_tid = ''
    try:
        for f in entry.rglob('*'):
            if f.is_file():
                files.append(f)
                try:
                    total_size += f.stat().st_size
                except OSError:
                    pass
                if f.name.lower() == 'title.tmd':
                    has_tmd = True
                    wup_tid = _read_tmd_title_id(f)
    except OSError:
        return None
    if not files:
        return None
    return {
        'name': entry.name,
        'path': str(entry),
        'file_count': len(files),
        'total_bytes': total_size,
        'size_text': format_bytes(total_size),
        'has_tmd': has_tmd,
        'wup_tid': wup_tid,
        'thumb': '',
    }


def scan_wup_packages(root_dir: str | Path) -> list[dict]:
    """Scan a directory (or its install/ subfolder) for compiled WUP folders and Homebrew .wuhb files."""
    if not root_dir:
        return []
    root = Path(root_dir)
    if not root.exists() or not root.is_dir():
        return []
    # If the user selected a single compiled WUP folder directly (contains title.tmd), return it
    if (root / 'title.tmd').is_file():
        info = _scan_dir_entry(root)
        if info and info['has_tmd']:
            info['pkg_type'] = 'wup'
            return [info]
    # If pointing at an SD card root that has install/, scan install/
    install_sub = root / 'install'
    scan_base = install_sub if install_sub.is_dir() and not any((c / 'title.tmd').is_file() for c in root.iterdir() if c.is_dir()) else root

    items = []
    try:
        for entry in sorted(scan_base.iterdir(), key=lambda p: p.name.lower()):
            if entry.name.startswith('.'):
                continue
            if entry.is_dir():
                info = _scan_dir_entry(entry)
                if info and info['has_tmd']:
                    info['pkg_type'] = 'wup'
                    items.append(info)
            elif entry.is_file() and entry.suffix.lower() == '.wuhb':
                try:
                    sz = entry.stat().st_size
                except OSError:
                    sz = 0
                items.append({
                    'name': entry.stem,
                    'path': str(entry),
                    'file_count': 1,
                    'total_bytes': sz,
                    'size_text': format_bytes(sz),
                    'has_tmd': False,
                    'wup_tid': '',
                    'thumb': '',
                    'pkg_type': 'wuhb',
                })
    except OSError:
        return []
    return items


def scan_wup_packages_multi(root_dirs: list[str | Path]) -> list[dict]:
    """Scan one or more directories for compiled WUP packages, deduplicated by resolved path."""
    seen_paths = set()
    seen_names = set()
    merged = []
    for d in root_dirs:
        if not d:
            continue
        for item in scan_wup_packages(d):
            rp = os.path.normcase(os.path.abspath(item['path']))
            if rp in seen_paths or item['name'].lower() in seen_names:
                continue
            seen_paths.add(rp)
            seen_names.add(item['name'].lower())
            merged.append(item)
    merged.sort(key=lambda x: x['name'].lower())
    return merged


def _recv_exact(sock: socket.socket, n: int, stop_event: threading.Event) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        if stop_event.is_set():
            raise ConnectionError('Server stopped')
        try:
            chunk = sock.recv(n - len(buf))
        except socket.timeout:
            continue
        if not chunk:
            raise ConnectionError('Client disconnected')
        buf.extend(chunk)
    return bytes(buf)


def _send_packet(sock: socket.socket, status: int, payload: bytes = b'') -> int:
    header = struct.pack('>4sBBHI', MAGIC, VERSION, status, 0, len(payload))
    packet = header + payload
    sock.sendall(packet)
    return len(packet)


def _safe_resolve(root: Path, rel_path: str) -> Optional[Path]:
    rel_clean = rel_path.strip('/\\')
    base = root.resolve()
    target = (base / rel_clean).resolve()
    try:
        target.relative_to(base)
    except ValueError:
        return None
    return target


class TransferServer:
    """Protocol-compatible NFSA TCP/UDP server for Wii U Transfer Tools."""

    def __init__(
        self,
        root_dir: str | Path,
        tcp_port: int = TCP_PORT,
        udp_port: int = UDP_DISCOVERY_PORT,
        on_event: Optional[Callable[[str, str], None]] = None,
        allowed_names: Optional[set[str]] = None,
        extra_roots: Optional[list[str | Path]] = None,
    ) -> None:
        self._lock = threading.Lock()
        self._root = Path(root_dir).resolve()
        self._extra_roots = [Path(p).resolve() for p in (extra_roots or []) if p]
        self.tcp_port = tcp_port
        self.udp_port = udp_port
        self._on_event = on_event
        self._allowed = set(allowed_names) if allowed_names else None

        self._stop_event = threading.Event()
        self._running = False
        self._tcp_sock: Optional[socket.socket] = None
        self._udp_sock: Optional[socket.socket] = None
        self._tcp_thread: Optional[threading.Thread] = None
        self._udp_thread: Optional[threading.Thread] = None

        self._active_clients: set[str] = set()
        self._bytes_sent_total = 0
        self._bytes_sent_window = 0
        self._current_pkg = ''
        self._current_file = ''
        self._pkg_totals: dict[str, int] = {}
        self._pkg_sent: dict[str, int] = {}
        self._completed_pkgs: set[str] = set()

    def _emit(self, level: str, message: str) -> None:
        if self._on_event:
            self._on_event(level, message)

    @property
    def is_running(self) -> bool:
        return self._running

    def get_root(self) -> Path:
        with self._lock:
            return self._root

    def get_roots(self) -> list[Path]:
        with self._lock:
            out = [self._root]
            for r in self._extra_roots:
                if r not in out:
                    out.append(r)
            return out

    def _resolve_across_roots(self, rel_path: str) -> Optional[Path]:
        for r in self.get_roots():
            install_sub = r / 'install'
            eff = install_sub if install_sub.is_dir() and not any((c / 'title.tmd').is_file() for c in r.iterdir() if c.is_dir()) else r
            cand = _safe_resolve(eff, rel_path)
            if cand and cand.exists():
                return cand
        return None

    def set_root(self, path: str | Path, allowed_names: Optional[set[str]] = None, extra_roots: Optional[list[str | Path]] = None) -> None:
        resolved = Path(path).resolve()
        with self._lock:
            self._root = resolved
            if extra_roots is not None:
                self._extra_roots = [Path(p).resolve() for p in extra_roots if p]
            self._allowed = set(allowed_names) if allowed_names else None

    def get_stats(self, reset_window: bool = True) -> dict:
        with self._lock:
            window_bytes = self._bytes_sent_window
            if reset_window:
                self._bytes_sent_window = 0
            cur_pkg = self._current_pkg
            cur_pkg_total = self._pkg_totals.get(cur_pkg, 0) if cur_pkg else 0
            cur_pkg_sent = min(self._pkg_sent.get(cur_pkg, 0), cur_pkg_total) if cur_pkg else 0
            return {
                'active_clients': sorted(self._active_clients),
                'client_count': len(self._active_clients),
                'bytes_sent_total': self._bytes_sent_total,
                'bytes_sent_window': window_bytes,
                'current_pkg': cur_pkg,
                'current_file': self._current_file,
                'pkg_bytes_sent': cur_pkg_sent,
                'pkg_total_bytes': cur_pkg_total,
                'completed_pkgs': sorted(self._completed_pkgs),
            }

    def start(self) -> None:
        if self._running:
            return
        root = self.get_root()
        if not root.exists():
            root.mkdir(parents=True, exist_ok=True)
        self._stop_event.clear()
        with self._lock:
            self._active_clients.clear()
            self._bytes_sent_window = 0

        tcp_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        tcp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        tcp_sock.settimeout(0.5)
        tcp_sock.bind(('0.0.0.0', self.tcp_port))
        tcp_sock.listen(8)

        udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        udp_sock.settimeout(0.5)
        udp_sock.bind(('0.0.0.0', self.udp_port))

        self._tcp_sock = tcp_sock
        self._udp_sock = udp_sock
        self._running = True
        self._udp_thread = threading.Thread(target=self._udp_loop, daemon=True)
        self._tcp_thread = threading.Thread(target=self._tcp_loop, daemon=True)
        self._udp_thread.start()
        self._tcp_thread.start()
        self._emit('OK', f'{get_local_ip()}:{self.tcp_port} (UDP {self.udp_port})')

    def stop(self) -> None:
        if not self._running and self._tcp_sock is None and self._udp_sock is None:
            return
        self._stop_event.set()
        self._running = False
        for s in (self._tcp_sock, self._udp_sock):
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass
        self._tcp_sock = None
        self._udp_sock = None
        for t in (self._tcp_thread, self._udp_thread):
            if t is not None and t.is_alive():
                t.join(timeout=1.2)
        self._tcp_thread = None
        self._udp_thread = None
        with self._lock:
            self._active_clients.clear()
            self._bytes_sent_window = 0

    def _udp_loop(self) -> None:
        sock = self._udp_sock
        if sock is None:
            return
        while not self._stop_event.is_set():
            try:
                data, addr = sock.recvfrom(256)
            except socket.timeout:
                continue
            except OSError:
                break
            if data.startswith(b'NETFSA_DISCOVER'):
                reply = f'NETFSA_HERE|{socket.gethostname()}|{self.tcp_port}'.encode('utf-8')
                try:
                    sock.sendto(reply, addr)
                    self._emit('INFO', f'UDP discovery -> {addr[0]}')
                except OSError:
                    pass

    def _tcp_loop(self) -> None:
        sock = self._tcp_sock
        if sock is None:
            return
        while not self._stop_event.is_set():
            try:
                conn, addr = sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle_client, args=(conn, addr), daemon=True).start()

    def _record_sent(self, count: int, pkg_name: str = '') -> None:
        with self._lock:
            self._bytes_sent_total += count
            self._bytes_sent_window += count
            if pkg_name:
                new_sent = self._pkg_sent.get(pkg_name, 0) + count
                self._pkg_sent[pkg_name] = new_sent
                total = self._pkg_totals.get(pkg_name, 0)
                if total > 0 and new_sent >= total:
                    self._completed_pkgs.add(pkg_name)

    def _handle_client(self, conn: socket.socket, addr: tuple[str, int]) -> None:
        client_ip = addr[0]
        conn.settimeout(20.0)
        try:
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            conn.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
            conn.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 2 * 1024 * 1024)
        except OSError:
            pass
        with self._lock:
            self._active_clients.add(client_ip)
        self._emit('OK', f'Wii U connected: {client_ip}')

        open_files: dict[str, object] = {}
        try:
            while not self._stop_event.is_set():
                hdr = _recv_exact(conn, 12, self._stop_event)
                magic, ver, cmd, _flags, payload_len = struct.unpack('>4sBBHI', hdr)
                if magic != MAGIC or ver != VERSION:
                    self._record_sent(_send_packet(conn, STATUS_ERR_BAD, b'Bad header'))
                    continue
                payload = _recv_exact(conn, payload_len, self._stop_event) if payload_len > 0 else b''
                root = self.get_root()
                install_sub = root / 'install'
                effective_root = install_sub if install_sub.is_dir() and not any((c / 'title.tmd').is_file() for c in root.iterdir() if c.is_dir()) else root

                if cmd == CMD_PING:
                    self._record_sent(_send_packet(conn, STATUS_OK, b'PONG'))
                elif cmd == CMD_LIST:
                    sub = payload.decode('utf-8', errors='replace').strip('\x00')
                    lines = []
                    if not sub:
                        pkgs = scan_wup_packages_multi(self.get_roots())
                        with self._lock:
                            allowed = self._allowed
                            if allowed:
                                pkgs = [p for p in pkgs if p['name'] in allowed]
                            for pkg in pkgs:
                                self._pkg_totals[pkg['name']] = pkg['total_bytes']
                        for pkg in pkgs:
                            lines.append(f"D|{pkg['name']}|{pkg['total_bytes']}|{pkg['file_count']}")
                    else:
                        pkg_head = sub.strip('/\\').split('/')[0].split('\\')[0]
                        with self._lock:
                            if pkg_head:
                                self._pkg_sent[pkg_head] = 0
                                self._completed_pkgs.discard(pkg_head)
                        target = self._resolve_across_roots(sub)
                        if not target or not target.is_dir():
                            self._record_sent(_send_packet(conn, STATUS_ERR_NF))
                            continue
                        for child in sorted(target.iterdir()):
                            kind = 'D' if child.is_dir() else 'F'
                            sz = child.stat().st_size if child.is_file() else 0
                            lines.append(f'{kind}|{child.name}|{sz}|0')
                    self._record_sent(_send_packet(conn, STATUS_OK, '\n'.join(lines).encode('utf-8')))
                elif cmd == CMD_STAT:
                    rel = payload.decode('utf-8', errors='replace').strip('\x00')
                    target = self._resolve_across_roots(rel)
                    if not target or not target.exists():
                        self._record_sent(_send_packet(conn, STATUS_ERR_NF))
                        continue
                    is_dir = 1 if target.is_dir() else 0
                    size = target.stat().st_size if target.is_file() else 0
                    self._record_sent(_send_packet(conn, STATUS_OK, struct.pack('>BQ', is_dir, size)))
                elif cmd == CMD_READ:
                    if len(payload) < 12:
                        self._record_sent(_send_packet(conn, STATUS_ERR_BAD))
                        continue
                    offset, length = struct.unpack('>QI', payload[:12])
                    rel = payload[12:].decode('utf-8', errors='replace').strip('\x00')
                    length = min(length, MAX_READ_CHUNK)
                    target = self._resolve_across_roots(rel)
                    if not target or not target.is_file():
                        self._record_sent(_send_packet(conn, STATUS_ERR_NF))
                        continue
                    key = str(target)
                    fp = open_files.get(key)
                    if fp is None:
                        fp = open(target, 'rb')
                        open_files[key] = fp
                    fp.seek(offset)
                    self._record_sent(_send_packet(conn, STATUS_OK, fp.read(length)))
                elif cmd == CMD_CLOSE:
                    rel = payload.decode('utf-8', errors='replace').strip('\x00')
                    target = self._resolve_across_roots(rel)
                    if target:
                        fp = open_files.pop(str(target), None)
                        if fp:
                            fp.close()
                    self._record_sent(_send_packet(conn, STATUS_OK))
                elif cmd == CMD_STREAM:
                    rel = payload.decode('utf-8', errors='replace').strip('\x00')
                    target = self._resolve_across_roots(rel)
                    if not target or not target.is_file():
                        self._record_sent(_send_packet(conn, STATUS_ERR_NF))
                        continue
                    pkg_head = rel.strip('/\\').split('/')[0].split('\\')[0]
                    with self._lock:
                        self._current_pkg = pkg_head
                        self._current_file = rel
                    file_size = target.stat().st_size
                    self._record_sent(_send_packet(conn, STATUS_OK, struct.pack('>Q', file_size)))
                    stream_chunk = 512 * 1024
                    buf = bytearray(stream_chunk)
                    mv = memoryview(buf)
                    with open(target, 'rb', buffering=0) as sf:
                        rem = file_size
                        while rem > 0 and not self._stop_event.is_set():
                            n_read = sf.readinto(mv[:min(stream_chunk, rem)])
                            if not n_read:
                                break
                            conn.sendall(mv[:n_read])
                            rem -= n_read
                            self._record_sent(n_read, pkg_head)
                else:
                    self._record_sent(_send_packet(conn, STATUS_ERR_BAD))
        except (ConnectionError, OSError):
            pass
        finally:
            for fp in open_files.values():
                try:
                    fp.close()
                except OSError:
                    pass
            try:
                conn.close()
            except OSError:
                pass
            with self._lock:
                self._active_clients.discard(client_ip)


def detect_removable_drives() -> list[dict]:
    """Detect removable USB/SD drives on Windows (including Wii U SD detection)."""
    drives = []
    if WIN:
        bitmask = ctypes.windll.kernel32.GetLogicalDrives()
        for i in range(26):
            if not (bitmask & (1 << i)):
                continue
            letter = f'{chr(65 + i)}:\\'
            dtype = ctypes.windll.kernel32.GetDriveTypeW(letter)
            if not os.path.isdir(letter):
                continue
            is_wiiu = os.path.isdir(os.path.join(letter, 'wiiu'))
            # Accept DRIVE_REMOVABLE (2), and also DRIVE_FIXED (3, non-system) if it looks like a Wii U SD/USB
            sys_drive = (os.environ.get('SystemDrive') or 'C:').upper().rstrip('\\') + '\\'
            if dtype != 2:
                if dtype != 3 or letter.upper() == sys_drive or not (is_wiiu or os.path.isdir(os.path.join(letter, 'install'))):
                    continue
            vol_buf = ctypes.create_unicode_buffer(256)
            ctypes.windll.kernel32.GetVolumeInformationW(letter, vol_buf, 256, None, None, None, None, 0)
            label = vol_buf.value.strip() or 'USB/SD'
            try:
                usage = shutil.disk_usage(letter)
                free_txt = format_bytes(usage.free)
            except OSError:
                free_txt = ''
            drives.append({
                'path': letter,
                'label': f'{letter} ({label})' + (f' · {free_txt}' if free_txt else ''),
                'is_wiiu_sd': is_wiiu,
            })
        # Prefer Wii U SD cards first
        drives.sort(key=lambda d: (not d['is_wiiu_sd'], d['path']))
    elif sys.platform == 'darwin':
        vol_root = '/Volumes'
        if os.path.isdir(vol_root):
            for name in sorted(os.listdir(vol_root)):
                p = os.path.join(vol_root, name)
                if not os.path.isdir(p) or os.path.islink(p) or name.startswith('.'):
                    continue
                is_wiiu = os.path.isdir(os.path.join(p, 'wiiu'))
                try:
                    free_txt = format_bytes(shutil.disk_usage(p).free)
                except OSError:
                    free_txt = ''
                drives.append({
                    'path': p,
                    'label': f'{name}' + (f' · {free_txt}' if free_txt else ''),
                    'is_wiiu_sd': is_wiiu,
                })
            drives.sort(key=lambda d: (not d['is_wiiu_sd'], d['path']))
    else:
        # Linux removable drives (/media/$USER, /run/media/$USER, /mnt)
        user = os.environ.get('USER') or ''
        roots = [f'/media/{user}', f'/run/media/{user}', '/media', '/mnt']
        seen_paths = set()
        for rdir in roots:
            if not rdir or not os.path.isdir(rdir):
                continue
            for name in sorted(os.listdir(rdir)):
                p = os.path.join(rdir, name)
                if p in seen_paths or not os.path.isdir(p) or name.startswith('.') or name == user:
                    continue
                if not os.path.ismount(p):
                    continue
                seen_paths.add(p)
                is_wiiu = os.path.isdir(os.path.join(p, 'wiiu'))
                try:
                    free_txt = format_bytes(shutil.disk_usage(p).free)
                except OSError:
                    free_txt = ''
                drives.append({
                    'path': p,
                    'label': f'{name}' + (f' · {free_txt}' if free_txt else ''),
                    'is_wiiu_sd': is_wiiu,
                })
        drives.sort(key=lambda d: (not d['is_wiiu_sd'], d['path']))
    return drives


def detect_android_devices() -> list[dict]:
    """Detect connected Android devices via ADB or Windows Portable Devices (MTP)."""
    devices = []
    seen = set()
    # 1. Try ADB if installed
    try:
        r = subprocess.run(['adb', 'devices', '-l'], capture_output=True, text=True, timeout=3, creationflags=NO_WINDOW)
        if r.returncode == 0:
            for line in r.stdout.splitlines()[1:]:
                parts = line.split()
                if len(parts) >= 2 and parts[1] == 'device':
                    serial = parts[0]
                    model = next((p.split(':', 1)[1] for p in parts[2:] if p.startswith('model:')), serial)
                    key = f'adb:{serial}'
                    if key not in seen:
                        seen.add(key)
                        devices.append({'id': key, 'kind': 'adb', 'serial': serial, 'label': f'{model.replace("_", " ")} (ADB)'})
    except Exception:
        pass
    # 2. Try Windows Portable Devices (MTP) via PowerShell Shell.Application (matches any USB MTP phone regardless of Windows locale)
    if WIN:
        ps = (
            "$sh = New-Object -ComObject Shell.Application; "
            "$pc = $sh.Namespace(17); "
            "foreach ($it in $pc.Items()) { "
            "  if ($it.Path -match 'usb#|wpdbusenumroot#' -or ($it.Path -like '::*' -and $it.Type -match 'Phone|Mobile|Portable|MTP|Android|Dispositivo|Tel|Celular|Appareil|Gerät|Apparaat')) { "
            "    Write-Output ($it.Name + '|' + $it.Path) "
            "  } "
            "}"
        )
        try:
            r = subprocess.run(
                ['powershell', '-NoProfile', '-WindowStyle', 'Hidden', '-Command', ps],
                capture_output=True, text=True, timeout=5, creationflags=NO_WINDOW,
            )
            if r.returncode == 0:
                for line in r.stdout.splitlines():
                    if '|' in line:
                        name, p = line.split('|', 1)
                        key = f'mtp:{name.strip()}'
                        if key not in seen and name.strip():
                            seen.add(key)
                            devices.append({'id': key, 'kind': 'mtp', 'name': name.strip(), 'mtp_path': p.strip(), 'label': f'{name.strip()} (MTP)'})
        except Exception:
            pass
    elif sys.platform.startswith('linux'):
        # Linux native GVfs MTP mounts (/run/user/<uid>/gvfs/mtp:host=...)
        uid = os.getuid() if hasattr(os, 'getuid') else 1000
        gvfs_dir = f'/run/user/{uid}/gvfs'
        if os.path.isdir(gvfs_dir):
            try:
                for entry in sorted(os.listdir(gvfs_dir)):
                    if not entry.startswith('mtp:'):
                        continue
                    mount_path = os.path.join(gvfs_dir, entry)
                    if not os.path.isdir(mount_path):
                        continue
                    # Pick the first writable storage subfolder (e.g. "Internal shared storage")
                    storage = mount_path
                    try:
                        subs = [os.path.join(mount_path, s) for s in sorted(os.listdir(mount_path)) if os.path.isdir(os.path.join(mount_path, s))]
                        if subs:
                            storage = subs[0]
                    except OSError:
                        pass
                    pretty = entry.replace('mtp:host=', '').replace('_', ' ').strip() or 'Android USB'
                    key = f'gvfs:{entry}'
                    if key not in seen:
                        seen.add(key)
                        devices.append({'id': key, 'kind': 'folder', 'path': storage, 'label': f'{pretty} (MTP)'})
            except OSError:
                pass
    return devices


def install_wiiu_transfer_tools_to_sd(sd_root: str) -> str:
    """Safely add WiiU_Transfer.wuhb and WiiU_Transfer_Updater.wps to a Wii U SD card without deleting or touching existing files."""
    latest = fetch_latest_release()
    root = Path(sd_root)
    if root.name.lower() == 'wiiu':
        root = root.parent
    app_dest = root / 'wiiu' / 'apps' / 'WiiU_Transfer.wuhb'
    plugin_dest = root / 'wiiu' / 'environments' / 'aroma' / 'plugins' / 'WiiU_Transfer_Updater.wps'
    # Additive only: create missing folders without ever removing or modifying existing apps/plugins
    app_dest.parent.mkdir(parents=True, exist_ok=True)
    plugin_dest.parent.mkdir(parents=True, exist_ok=True)

    for url, dest in ((latest['wuhb_url'], app_dest), (latest['wps_url'], plugin_dest)):
        req = urllib.request.Request(url, headers={'User-Agent': '3DiiU-Builder'})
        part = dest.with_suffix(dest.suffix + '.part')
        try:
            try:
                resp_ctx = urllib.request.urlopen(req, timeout=45)
            except urllib.error.URLError:
                import ssl
                resp_ctx = urllib.request.urlopen(req, timeout=45, context=ssl._create_unverified_context())
            with resp_ctx as resp, open(part, 'wb') as out:
                shutil.copyfileobj(resp, out, length=256 * 1024)
            if not part.is_file() or part.stat().st_size == 0:
                raise RuntimeError(f'Downloaded file is empty: {dest.name}')
            os.replace(part, dest)
        except Exception:
            try:
                if part.exists():
                    part.unlink()
            except OSError:
                pass
            raise
    # Also install bundled 3Dii-U Log Relay Aroma plugin (runs only in Wii U Menu, 0% overhead in games)
    _here = Path(__file__).resolve().parent
    for _cand in (
        _here.parent / 'tools' / 'aroma_log_relay' / '3DiiU_LogRelay.wps',
        _here.parent / 'engine' / 'tools' / 'aroma_log_relay' / '3DiiU_LogRelay.wps',
    ):
        if _cand.is_file():
            try:
                shutil.copy2(_cand, plugin_dest.parent / '3DiiU_LogRelay.wps')
            except OSError:
                pass
            break
    return latest.get('version', DEFAULT_TT_VERSION)


def copy_packages_to_install(
    pkg_paths: list[str],
    dest_root: str,
    on_progress: Optional[Callable[[float, str], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> int:
    """Copy compiled WUP folders into <dest_root>/install/<pkg> and Homebrew .wuhb files into <dest_root>/wiiu/apps/<name>.wuhb (additive only)."""
    base = Path(dest_root)
    sd_root = base.parent if base.name.lower() in ('install', 'wiiu') else base
    install_dir = base if base.name.lower() == 'install' else (sd_root / 'install')
    apps_dir = sd_root / 'wiiu' / 'apps'

    # Calculate total bytes for accurate progress
    file_jobs = []
    total_bytes = 0
    for p_str in pkg_paths:
        src = Path(p_str)
        if src.is_file() and src.suffix.lower() == '.wuhb':
            apps_dir.mkdir(parents=True, exist_ok=True)
            sz = src.stat().st_size
            total_bytes += sz
            file_jobs.append((src.stem, src, apps_dir / src.name, sz))
            continue
        if not src.is_dir():
            continue
        install_dir.mkdir(parents=True, exist_ok=True)
        pkg_name = src.name
        for f in src.rglob('*'):
            if f.is_file():
                rel = f.relative_to(src)
                sz = f.stat().st_size
                total_bytes += sz
                file_jobs.append((pkg_name, f, install_dir / pkg_name / rel, sz))

    copied_bytes = 0
    buf_size = 1024 * 1024  # 1 MB chunks for smoother USB/SD throughput
    copied_pkgs = set()
    t_start = time.monotonic()
    last_cb = 0.0
    total_mb = total_bytes / (1024 * 1024) if total_bytes > 0 else 0.0
    for pkg_name, src_f, dst_f, _sz in file_jobs:
        if cancel_event and cancel_event.is_set():
            break
        dst_f.parent.mkdir(parents=True, exist_ok=True)
        with open(src_f, 'rb') as fin, open(dst_f, 'wb') as fout:
            while True:
                if cancel_event and cancel_event.is_set():
                    break
                chunk = fin.read(buf_size)
                if not chunk:
                    break
                fout.write(chunk)
                copied_bytes += len(chunk)
                now = time.monotonic()
                if on_progress and total_bytes > 0 and (now - last_cb >= 0.12 or copied_bytes >= total_bytes):
                    last_cb = now
                    elapsed = max(0.05, now - t_start)
                    speed_mb = (copied_bytes / (1024 * 1024)) / elapsed
                    done_mb = copied_bytes / (1024 * 1024)
                    label = f"{pkg_name}  ·  {done_mb:.0f} / {total_mb:.0f} MB ({speed_mb:.1f} MB/s)"
                    on_progress(min(1.0, copied_bytes / total_bytes), label)
                time.sleep(0)  # yield GIL so Qt UI thread stays 100% responsive
        copied_pkgs.add(pkg_name)
    if on_progress and not (cancel_event and cancel_event.is_set()):
        on_progress(1.0, '')
    return len(copied_pkgs)


def copy_packages_to_android(
    pkg_paths: list[str],
    target_device: dict,
    on_progress: Optional[Callable[[float, str], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> int:
    """Copy compiled WUP packages to /WiiU_Transfer on Android (default folder of Wii U Transfer Tools Android app)."""
    kind = target_device.get('kind', 'folder')
    if kind == 'folder':
        base = Path(target_device['path'])
        dst_base = base if base.name.lower() == 'wiiu_transfer' else (base / 'WiiU_Transfer')
        dst_base.mkdir(parents=True, exist_ok=True)
        # Copy packages directly inside WiiU_Transfer/<pkg_name>
        file_jobs = []
        total_bytes = 0
        for p_str in pkg_paths:
            src_dir = Path(p_str)
            if not src_dir.is_dir():
                continue
            pkg_name = src_dir.name
            for f in src_dir.rglob('*'):
                if f.is_file():
                    rel = f.relative_to(src_dir)
                    sz = f.stat().st_size
                    total_bytes += sz
                    file_jobs.append((pkg_name, f, dst_base / pkg_name / rel, sz))
        copied_bytes = 0
        copied_pkgs = set()
        for pkg_name, src_f, dst_f, _sz in file_jobs:
            if cancel_event and cancel_event.is_set():
                break
            dst_f.parent.mkdir(parents=True, exist_ok=True)
            with open(src_f, 'rb') as fin, open(dst_f, 'wb') as fout:
                while True:
                    if cancel_event and cancel_event.is_set():
                        break
                    chunk = fin.read(512 * 1024)
                    if not chunk:
                        break
                    fout.write(chunk)
                    copied_bytes += len(chunk)
                    if on_progress and total_bytes > 0:
                        on_progress(min(1.0, copied_bytes / total_bytes), pkg_name)
            copied_pkgs.add(pkg_name)
        if on_progress and not (cancel_event and cancel_event.is_set()):
            on_progress(1.0, '')
        return len(copied_pkgs)

    total = max(1, len(pkg_paths))
    done = 0
    if kind == 'adb':
        serial = target_device['serial']
        subprocess.run(['adb', '-s', serial, 'shell', 'mkdir', '-p', '/sdcard/WiiU_Transfer'],
                       capture_output=True, creationflags=NO_WINDOW)
        for idx, p_str in enumerate(pkg_paths):
            if cancel_event and cancel_event.is_set():
                break
            pkg_name = Path(p_str).name
            if on_progress:
                on_progress(idx / total, pkg_name)
            r = subprocess.run(['adb', '-s', serial, 'push', p_str, f'/sdcard/WiiU_Transfer/{pkg_name}'],
                               capture_output=True, creationflags=NO_WINDOW)
            if r.returncode != 0:
                raise RuntimeError(r.stderr.decode('utf-8', errors='replace').strip() or 'ADB push failed')
            done += 1
            if on_progress:
                on_progress(done / total, pkg_name)
        return done

    if kind == 'mtp':
        dev_name = target_device['name'].replace("'", "''")
        for idx, p_str in enumerate(pkg_paths):
            if cancel_event and cancel_event.is_set():
                break
            src_path = Path(p_str).resolve()
            pkg_name = src_path.name
            expected_files = sum(1 for f in src_path.rglob('*') if f.is_file())
            if on_progress:
                on_progress(idx / total, pkg_name)
            src_esc = str(src_path).replace("'", "''")
            pkg_esc = pkg_name.replace("'", "''")
            # Shell.Application CopyHere over MTP is asynchronous: wait until target folder & files actually finish copying!
            ps = (
                "$ErrorActionPreference = 'Stop'; "
                "$sh = New-Object -ComObject Shell.Application; "
                f"$dev = ($sh.Namespace(17).Items() | Where-Object {{ $_.Name -eq '{dev_name}' }} | Select-Object -First 1); "
                "if (-not $dev) { throw 'Dispositivo Android desconectado' }; "
                "$storage = ($dev.GetFolder.Items() | Select-Object -First 1); "
                "if (-not $storage) { throw 'Almacenamiento no accesible (desbloquea el celular y elige Transferencia de archivos)' }; "
                "$dest = ($storage.GetFolder.Items() | Where-Object { $_.Name -ieq 'WiiU_Transfer' } | Select-Object -First 1); "
                "if (-not $dest) { "
                "  $storage.GetFolder.NewFolder('WiiU_Transfer'); "
                "  for ($w = 0; $w -lt 15 -and -not $dest; $w++) { "
                "    Start-Sleep -Milliseconds 400; "
                "    $dest = ($storage.GetFolder.Items() | Where-Object { $_.Name -ieq 'WiiU_Transfer' } | Select-Object -First 1); "
                "  } "
                "}; "
                "if (-not $dest) { throw 'No se pudo crear la carpeta WiiU_Transfer en Android' }; "
                "$destFolder = $dest.GetFolder; "
                f"$destFolder.CopyHere('{src_esc}', 16); "
                "$lastCount = -1; $stall = 0; $foundPkg = $null; "
                f"$expected = {expected_files}; "
                "for ($i = 0; $i -lt 600; $i++) { "
                "  Start-Sleep -Milliseconds 500; "
                f"  $foundPkg = ($destFolder.Items() | Where-Object {{ $_.Name -ieq '{pkg_esc}' }} | Select-Object -First 1); "
                "  if ($foundPkg) { "
                "    $cnt = @($foundPkg.GetFolder.Items()).Count; "
                "    if ($cnt -ge $expected -and $expected -gt 0) { Start-Sleep -Milliseconds 1200; break } "
                "    if ($cnt -gt $lastCount) { $lastCount = $cnt; $stall = 0 } else { $stall++ } "
                "    if ($stall -ge 30 -and $cnt -gt 0) { break } "
                "  } else { "
                "    $stall++; if ($stall -ge 20) { break } "
                "  } "
                "}; "
                "if (-not $foundPkg -or @($foundPkg.GetFolder.Items()).Count -eq 0) { "
                "  throw 'La copia MTP no se completó en el dispositivo. Verifica que esté desbloqueado en modo Transferencia de archivos.' "
                "}"
            )
            r = subprocess.run(
                ['powershell', '-NoProfile', '-WindowStyle', 'Hidden', '-Command', ps],
                capture_output=True, text=True, creationflags=NO_WINDOW,
            )
            if r.returncode != 0:
                raise RuntimeError(r.stderr.strip() or 'MTP copy failed')
            done += 1
            if on_progress:
                on_progress(done / total, pkg_name)
        return done

    return 0


ANDROID_HTTP_PORT = 7335


class AndroidHttpServer:
    """Universal zero-driver Wi-Fi HTTP server for Android devices (streams WUP folders as .zip)."""

    def __init__(self, pkg_paths: list[str], port: int = ANDROID_HTTP_PORT) -> None:
        self.port = port
        self.pkgs: dict[str, Path] = {}
        for p in pkg_paths:
            pp = Path(p)
            if pp.is_dir():
                self.pkgs[pp.name] = pp
        self._httpd: Optional[http.server.ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    @property
    def is_running(self) -> bool:
        return self._httpd is not None

    @property
    def url(self) -> str:
        return f'http://{get_local_ip()}:{self.port}/'

    def start(self) -> str:
        if self._httpd:
            return self.url
        pkgs_ref = self.pkgs

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, format, *args):
                pass

            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                if parsed.path in ('/', '/index.html'):
                    rows = []
                    for name, pdir in sorted(pkgs_ref.items(), key=lambda x: x[0].lower()):
                        sz = sum(f.stat().st_size for f in pdir.rglob('*') if f.is_file())
                        href = '/dl/' + urllib.parse.quote(name, safe='') + '.zip'
                        rows.append(
                            f'<a class="card" href="{href}">'
                            f'<div class="title">{html.escape(name)}</div>'
                            f'<div class="meta">{format_bytes(sz)} · WUP .ZIP</div>'
                            f'<div class="btn">Download / Descargar</div></a>'
                        )
                    body = (
                        '<!doctype html><html><head><meta charset="utf-8">'
                        '<meta name="viewport" content="width=device-width,initial-scale=1">'
                        '<title>3Dii-U → Android</title><style>'
                        'body{margin:0;font-family:system-ui,sans-serif;background:#0d121c;color:#f5f8ff;padding:20px}'
                        'h1{font-size:20px;margin:0 0 6px;color:#2ae0ff}p{color:#91a0bc;font-size:13px;margin:0 0 18px}'
                        '.card{display:block;text-decoration:none;background:#141c2a;border:1px solid #26344b;'
                        'border-radius:14px;padding:16px;margin-bottom:12px;color:#f5f8ff}'
                        '.title{font-weight:700;font-size:16px;margin-bottom:4px}.meta{color:#91a0bc;font-size:12px;margin-bottom:10px}'
                        '.btn{display:inline-block;background:#00bceb;color:#07131a;font-weight:700;font-size:13px;'
                        'padding:8px 16px;border-radius:10px}</style></head><body>'
                        '<h1>3Dii-U Builder MOD → Android</h1>'
                        '<p>Tap a game to download (.ZIP), then open <b>Wii U Transfer Tools</b> and tap <b>+ Add Game</b>.</p>'
                        + (''.join(rows) or '<p>No games selected.</p>')
                        + '</body></html>'
                    ).encode('utf-8')
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/html; charset=utf-8')
                    self.send_header('Content-Length', str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return

                if parsed.path.startswith('/dl/') and parsed.path.endswith('.zip'):
                    name = urllib.parse.unquote(parsed.path[4:-4])
                    pdir = pkgs_ref.get(name)
                    if not pdir or not pdir.is_dir():
                        self.send_error(404)
                        return
                    # Build fast uncompressed ZIP in temp file so Android browser gets exact Content-Length
                    tmp_zip = pdir.parent / f'.{name}.android_tmp.zip'
                    try:
                        with zipfile.ZipFile(tmp_zip, 'w', compression=zipfile.ZIP_STORED) as zf:
                            for f in sorted(pdir.rglob('*')):
                                if f.is_file():
                                    zf.write(f, arcname=f'{name}/{f.relative_to(pdir).as_posix()}')
                        sz = tmp_zip.stat().st_size
                        self.send_response(200)
                        self.send_header('Content-Type', 'application/zip')
                        self.send_header('Content-Disposition', f'attachment; filename="{name}.zip"')
                        self.send_header('Content-Length', str(sz))
                        self.end_headers()
                        with open(tmp_zip, 'rb') as fp:
                            shutil.copyfileobj(fp, self.wfile, length=512 * 1024)
                    except (OSError, BrokenPipeError, ConnectionResetError):
                        pass
                    finally:
                        try:
                            if tmp_zip.exists():
                                tmp_zip.unlink()
                        except OSError:
                            pass
                    return
                self.send_error(404)

        httpd = http.server.ThreadingHTTPServer(('0.0.0.0', self.port), Handler)
        httpd.daemon_threads = True
        self._httpd = httpd
        self._thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        self._thread.start()
        return self.url

    def stop(self) -> None:
        if self._httpd:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except OSError:
                pass
            self._httpd = None
            self._thread = None

