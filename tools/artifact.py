#!/usr/bin/env python3
"""Erzeugt eine eigenständige Vorschau-Seite (alle Medien eingebettet) für das Claude-Artifact.
Aufruf: python3 tools/artifact.py <ausgabe.html>"""
import base64, io, json, os, sys, html
from datetime import datetime, timedelta, timezone
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, 'schedule.json')))
P = json.load(open(os.path.join(ROOT, 'posted.json'))) if os.path.exists(os.path.join(ROOT, 'posted.json')) else {}
def berlin(iso):
    d = datetime.fromisoformat(iso).astimezone(timezone.utc)
    # MEZ/MESZ grob: letzte So im März bis letzter So im Oktober = +2
    y = d.year
    def last_sun(m):
        x = datetime(y, m+1, 1, tzinfo=timezone.utc) - timedelta(days=1) if m < 12 else datetime(y, 12, 31, tzinfo=timezone.utc)
        return x - timedelta(days=(x.weekday()+1) % 7)
    off = 2 if last_sun(3).replace(hour=1) <= d < last_sun(10).replace(hour=1) else 1
    return d + timedelta(hours=off)
WD = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So']
def img(path):
    im = Image.open(path).convert('RGB'); im.thumbnail((540, 675))
    b = io.BytesIO(); im.save(b, 'JPEG', quality=80); return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
items = []
for p in S:
    done = p['id'] in P
    eff = P[p['id']]['posted_at'] if done else p['when']
    items.append((eff, p, done))
items.sort(key=lambda x: datetime.fromisoformat(x[0]))
nxt = next((p['id'] for _, p, d in items if not d), None)
cards = []
for eff, p, done in items:
    d = berlin(eff)
    when = f"{WD[d.weekday()]} {d:%d.%m.} · {d:%H:%M}"
    status = 'gepostet' if done else ('als Nächstes' if p['id'] == nxt else 'geplant')
    cls = 'done' if done else ('next' if p['id'] == nxt else 'plan')
    media = []
    for m in p['media']:
        f = os.path.join(ROOT, 'docs', m)
        if m.endswith('.mp4'):
            media.append(f'<video controls playsinline preload="metadata" src="data:video/mp4;base64,{base64.b64encode(open(f,"rb").read()).decode()}"></video>')
        else:
            media.append(f'<img alt="Folie" src="{img(f)}">')
    kind = {'image': 'Bild', 'carousel': f"Karussell · {len(p['media'])} Folien", 'reel': 'Reel'}[p['type']]
    cards.append(f'''<article class="post {cls}" id="{p['id']}">
<header><div><span class="when">{when}</span><span class="badge {cls}">{status}</span></div><span class="meta">{kind} · <code>{p['id']}</code></span></header>
<div class="strip">{''.join(media)}</div>
<p class="cap">{html.escape(p['caption'])}</p></article>''')
upcoming = sum(1 for _, _, d in items if not d)
page = f'''<title>Content-Plan @boatsync</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700&family=Barlow+Semi+Condensed:wght@600&family=JetBrains+Mono&display=swap">
<style>
/* Layout: eine Spalte Beitragskarten in Zeitfolge, Folien als horizontaler Streifen */
:root{{--bg:#0a0f16;--card:#121a24;--sunk:#0d141c;--fg:#e6edf3;--mut:#8a97a6;--line:#223040;--accent:#2fd39a;--ink:#06110c;
--display:"Barlow Semi Condensed",Inter,system-ui,sans-serif;--body:Inter,system-ui,sans-serif;--mono:"JetBrains Mono",ui-monospace,monospace;color-scheme:dark}}
body{{background:var(--bg);color:var(--fg);font-family:var(--body);font-size:15px}}
.wrap{{max-width:1080px;margin:0 auto;padding-block:24px 48px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));display:flex;flex-direction:column;gap:18px}}
h1{{font-family:var(--display);font-size:34px;margin:0;letter-spacing:-.3px;text-wrap:balance}}
.intro p{{color:var(--mut);margin:6px 0 0;max-width:65ch;line-height:1.5}}
.post{{background:var(--card);border-radius:16px;padding:16px;display:flex;flex-direction:column;gap:12px;min-width:0}}
.post.done{{opacity:.62}}
.post header{{display:flex;flex-wrap:wrap;justify-content:space-between;gap:6px 14px;align-items:baseline}}
.post header div{{display:flex;gap:10px;align-items:baseline}}
.when{{font-family:var(--display);font-size:22px;font-variant-numeric:tabular-nums}}
.meta{{color:var(--mut);font-size:13px}} code{{font-family:var(--mono);font-size:12px;color:var(--fg)}}
.badge{{font-size:11px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;padding:3px 9px;border-radius:99px;background:var(--line);color:var(--mut)}}
.badge.next{{background:var(--accent);color:var(--ink)}} .badge.done{{color:var(--accent)}}
.strip{{display:flex;gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;padding-bottom:6px;min-width:0}}
.strip img,.strip video{{height:340px;max-width:none;width:auto;aspect-ratio:4/5;border-radius:10px;scroll-snap-align:start;flex:none;background:#000}}
.strip video{{aspect-ratio:9/16}}
.cap{{white-space:pre-wrap;line-height:1.55;color:#c4cfda;background:var(--sunk);border-radius:10px;padding:12px 14px;margin:0;max-width:75ch}}
@media (max-width:600px){{.strip img,.strip video{{height:280px}}}}
</style>
<div class="wrap">
<div class="intro"><h1>Content-Plan @boatsync</h1>
<p>{upcoming} Beiträge geplant, Zeiten in Berliner Zeit. Für Änderungen schreib Claude im Thread die ID (z. B. <code>p07-compass</code>) und was anders soll. Stand {berlin(datetime.now(timezone.utc).isoformat()):%d.%m.%Y %H:%M}.</p></div>
{''.join(cards)}
</div>'''
open(sys.argv[1], 'w').write(page)
print(f"{len(page)/1e6:.1f} MB")
