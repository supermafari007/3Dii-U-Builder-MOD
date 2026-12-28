"""Generates builder/compat_live.json for OTA compatibility list updates (no Builder reinstall required)."""
from __future__ import annotations
from datetime import datetime, timezone
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import compat_i18n
import i18n


def build_feed(out_path: str | None = None) -> str:
    with open(os.path.join(HERE, 'compat.json'), encoding='utf-8') as f:
        compat = json.load(f)

    # Merge i18n notes into JSON-serializable format: lang -> { "platform:pid": note }
    notes_out: dict[str, dict[str, str]] = {}
    for lang in ('es', 'en', 'pt', 'fr', 'de', 'it', 'nl', 'ja'):
        merged: dict[str, str] = {}
        for (plat, pid), txt in compat_i18n.COMPAT_NOTES_BY_LANG.get(lang, {}).items():
            merged[f'{plat}:{pid}'] = txt
        if lang == 'es':
            for (plat, pid), txt in i18n.COMPAT_NOTES_ES.items():
                merged[f'{plat}:{pid}'] = txt
        if merged:
            notes_out[lang] = dict(sorted(merged.items()))

    feed = {
        'schema': 1,
        'updated_at': datetime.now(timezone.utc).strftime('%Y-%m-%d'),
        'compat': compat,
        'i18n': notes_out,
    }
    target = out_path or os.path.join(HERE, 'compat_live.json')
    with open(target, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(feed, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
    return target


if __name__ == '__main__':
    p = build_feed()
    print(f'Wrote {p} ({os.path.getsize(p):,} bytes)')
