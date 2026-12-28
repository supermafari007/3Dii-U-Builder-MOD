"""OTA live compatibility list sync for 3Dii-U Builder MOD.

Fetches `builder/compat_live.json` from GitHub `main` using ETag / If-None-Match so
users automatically receive updated game compatibility lists (and 8-language notes)
without downloading or reinstalling a new Builder release.
"""
from __future__ import annotations

import json
import os
import tempfile
import urllib.error
import urllib.request

FEED_URL = (
    "https://raw.githubusercontent.com/supermafari007/"
    "3Dii-U-Builder-MOD/main/builder/compat_live.json"
)
TIMEOUT_SEC = 10


def _cache_paths(data_dir: str) -> tuple[str, str]:
    return (
        os.path.join(data_dir, "compat_live_cache.json"),
        os.path.join(data_dir, "compat_live_meta.json"),
    )


def _validate_feed(data: object) -> bool:
    if not isinstance(data, dict):
        return False
    if data.get("schema") != 1:
        return False
    compat = data.get("compat")
    if not isinstance(compat, dict) or not isinstance(compat.get("_wiiu"), dict):
        return False
    i18n_map = data.get("i18n")
    if i18n_map is not None and not isinstance(i18n_map, dict):
        return False
    return True


def load_cached_feed(data_dir: str) -> dict | None:
    """Loads the locally cached OTA feed if valid; returns None if missing/corrupt."""
    cache_path, _ = _cache_paths(data_dir)
    if not os.path.isfile(cache_path):
        return None
    try:
        with open(cache_path, encoding="utf-8") as f:
            data = json.load(f)
        return data if _validate_feed(data) else None
    except (OSError, ValueError):
        return None


def _read_meta(meta_path: str) -> dict:
    try:
        with open(meta_path, encoding="utf-8") as f:
            m = json.load(f)
        return m if isinstance(m, dict) else {}
    except (OSError, ValueError):
        return {}


def _atomic_write_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".compat_", suffix=".tmp", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
            f.write("\n")
        os.replace(tmp, path)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def fetch_live_feed(data_dir: str, force: bool = False) -> tuple[str, dict | None, str]:
    """Checks GitHub for a newer compatibility feed.

    Returns `(status, feed_dict_or_None, updated_at)`:
      - `'updated'`: new feed downloaded, validated, and saved to local cache.
      - `'unchanged'`: HTTP 304 Not Modified (already up to date).
      - `'error'`: network/HTTP/validation error (caller keeps existing list).
    """
    cache_path, meta_path = _cache_paths(data_dir)
    meta = _read_meta(meta_path)
    etag = "" if force else str(meta.get("etag") or "")
    prev_date = str(meta.get("updated_at") or "")

    headers = {
        "User-Agent": "3Dii-U-Builder-MOD/CompatSync",
        "Accept": "application/json",
    }
    if etag and os.path.isfile(cache_path):
        headers["If-None-Match"] = etag

    req = urllib.request.Request(FEED_URL, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            new_etag = resp.headers.get("ETag") or ""
    except urllib.error.HTTPError as e:
        if e.code == 304:
            cached = load_cached_feed(data_dir)
            dt = str((cached or {}).get("updated_at") or prev_date)
            return ("unchanged", cached, dt)
        return ("error", None, prev_date)
    except Exception:
        return ("error", None, prev_date)

    try:
        data = json.loads(raw)
    except ValueError:
        return ("error", None, prev_date)

    if not _validate_feed(data):
        return ("error", None, prev_date)

    updated_at = str(data.get("updated_at") or "")
    try:
        _atomic_write_json(cache_path, data)
        _atomic_write_json(meta_path, {"etag": new_etag, "updated_at": updated_at})
    except OSError:
        pass
    return ("updated", data, updated_at)
