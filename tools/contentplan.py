#!/usr/bin/env python3
"""Erzeugt die Tabelle in CONTENT-PLAN.md aus content/posts.json, schedule.json und posted.json."""
import json, re
from datetime import datetime
from zoneinfo import ZoneInfo
P = {p['id']: p for p in json.load(open('content/posts.json'))}
S = json.load(open('schedule.json')); D = json.load(open('posted.json'))
B = ZoneInfo('Europe/Berlin'); W = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So']
rows = []
for s in S:
    i = s['id']; p = P[i]
    t = datetime.fromisoformat(D[i]['posted_at']) if i in D else datetime.fromisoformat(s['when'])
    t = t.astimezone(B); n = len(p.get('slides', []))
    fmt = 'Reel' if s['type'] == 'reel' else ('Bild' if n == 1 else f'Karussell ({n})')
    title = p.get('topic') or (re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', p['slides'][0]['title'])).replace(' .', '.').strip() if p.get('slides') else 'TWA is wrong (Animation)')
    rows.append((t, f"| {W[t.weekday()]} {t:%d.%m. %H:%M}{' (gepostet)' if i in D else ''} | {i} | {fmt} | {title} |"))
rows.sort()
h = open('CONTENT-PLAN.md').read().split('| Termin')[0]
open('CONTENT-PLAN.md', 'w').write(h + "| Termin | ID | Format | Thema |\n|---|---|---|---|\n" + "\n".join(r for _, r in rows) + "\n")
