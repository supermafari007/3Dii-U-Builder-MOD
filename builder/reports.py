"""Lightweight, privacy-safe report submission to Google Sheets (via Google Apps Script Web App)."""
import datetime
import json
import os
import platform
import re
import sys
import urllib.error
import urllib.request

# Paste your deployed Google Apps Script Web App URL here (see docs/google_sheets_reports.gs)
# Example: "https://script.google.com/macros/s/AKfycb.../exec"
REPORT_ENDPOINT_URL = 'https://script.google.com/macros/s/AKfycbwE_qUr_-wkrO04l4kwgLj74XEsVctR6I1I6am3R5uPUuZjSOthfo6G_8_hUhIT7JS_/exec'

TIMEOUT = 15
MAX_LOG_CHARS = 3500


def effective_endpoint():
    return (os.environ.get('THREEDII_REPORT_URL') or REPORT_ENDPOINT_URL or '').strip()


def sanitize_log(text):
    """Strip local user paths and trim to the last MAX_LOG_CHARS characters."""
    if not text:
        return ''
    out = str(text)
    out = re.sub(r'[A-Za-z]:\\Users\\[^\\\s]+', r'<USER>', out)
    out = re.sub(r'/Users/[^/\s]+', '/Users/<USER>', out)
    out = re.sub(r'/home/[^/\s]+', '/home/<USER>', out)
    if len(out) > MAX_LOG_CHARS:
        out = '...(truncated)...\n' + out[-MAX_LOG_CHARS:]
    return out.strip()


def os_label():
    if sys.platform == 'win32':
        return f'Windows {platform.release()} ({platform.machine()})'
    if sys.platform == 'darwin':
        return f'macOS {platform.mac_ver()[0]} ({platform.machine()})'
    return f'Linux {platform.release()} ({platform.machine()})'


def send_report(app_version, game_title, region_format, category, description, contact='', log_text=''):
    """POST a JSON report to the configured Google Sheets Apps Script endpoint.

    Returns (ok: bool, message: str).
    """
    game_title = (game_title or '').strip()
    description = (description or '').strip()
    if not game_title:
        return False, 'missing_game'
    if not description:
        return False, 'missing_desc'

    url = effective_endpoint()
    if not url:
        return False, 'not_configured'

    payload = {
        'timestamp': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC'),
        'version': str(app_version or ''),
        'os': os_label(),
        'game_title': game_title[:160],
        'region_format': (region_format or '').strip()[:80],
        'category': (category or 'Bug').strip()[:60],
        'description': description[:2500],
        'contact': (contact or '').strip()[:120],
        'log_excerpt': sanitize_log(log_text),
    }

    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            'Content-Type': 'application/json; charset=utf-8',
            'User-Agent': '3DiiU-Builder-MOD',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            status = getattr(resp, 'status', 200)
            body = resp.read(4096).decode('utf-8', 'replace')
            if 200 <= status < 300:
                return True, body or 'ok'
            return False, f'HTTP {status}'
    except urllib.error.HTTPError as e:
        return False, f'HTTP {e.code}'
    except Exception as e:
        return False, str(e)
