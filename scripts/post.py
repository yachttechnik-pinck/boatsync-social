#!/usr/bin/env python3
"""Postet fällige Beiträge aus schedule.json auf Instagram (Instagram API mit Instagram-Login).

Umgebung:
  IG_ACCESS_TOKEN  Instagram-Token (Pflicht, außer bei DRY_RUN)
  MEDIA_BASE_URL   öffentliche Basis-URL der Medien, z. B. https://user.github.io/repo
  DRY_RUN=1        nichts posten, nur prüfen und anzeigen
  POST_ID=<id>     genau diesen Beitrag posten (manueller Start), Zeitplan ignorieren
Nur Python-Standardbibliothek.
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

_TOK = os.environ.get("IG_ACCESS_TOKEN", "")
# Instagram-Login-Token beginnen mit "IG", Facebook-/Unified-Login-Token mit "EAA".
FB = _TOK.startswith("EAA")
_DEFAULT = "https://graph.facebook.com" if FB else "https://graph.instagram.com"
API = os.environ.get("IG_API_BASE", _DEFAULT) + "/" + os.environ.get("IG_API_VERSION", "v22.0")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEDULE = os.path.join(ROOT, "schedule.json")
POSTED = os.path.join(ROOT, "posted.json")
DRY = os.environ.get("DRY_RUN") == "1"
TOKEN = os.environ.get("IG_ACCESS_TOKEN", "")
# GitHub startet geplante Läufe oft bis zu 40 Min. zu spät. Darum läuft der Workflow alle 15 Min.;
# ein Beitrag, der in den nächsten 55 Min. fällig ist, wird abgewartet und pünktlich gepostet.
EARLY = timedelta(minutes=55)
BASE = os.environ.get("MEDIA_BASE_URL", "").rstrip("/")


def log(*a):
    print(*a, flush=True)


def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        raise SystemExit(f"API-Fehler {e.code} bei {method} {path}: {body}")


def reachable(url):
    try:
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status == 200
    except Exception:
        return False


def wait_ready(container_id, timeout_s=600):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        st = call("GET", container_id, fields="status_code,status").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise SystemExit(f"Container {container_id} meldet {st}")
        time.sleep(10)
    raise SystemExit(f"Container {container_id} nach {timeout_s} s nicht fertig")


def publish(user_id, post):
    urls = [f"{BASE}/{m}" for m in post["media"]]
    caption = post["caption"]
    kind = post["type"]
    if kind == "image":
        c = call("POST", f"{user_id}/media", image_url=urls[0], caption=caption)["id"]
    elif kind == "carousel":
        kids = []
        for u in urls:
            kid = call("POST", f"{user_id}/media", image_url=u, is_carousel_item="true")["id"]
            kids.append(kid)
        for kid in kids:
            wait_ready(kid)
        c = call("POST", f"{user_id}/media", media_type="CAROUSEL",
                 children=",".join(kids), caption=caption)["id"]
    elif kind == "reel":
        params = dict(media_type="REELS", video_url=urls[0], caption=caption, share_to_feed="true")
        if post.get("cover"):
            params["cover_url"] = f"{BASE}/{post['cover']}"
        c = call("POST", f"{user_id}/media", **params)["id"]
    else:
        raise SystemExit(f"Unbekannter Typ {kind}")
    wait_ready(c)
    return call("POST", f"{user_id}/media_publish", creation_id=c)["id"]


def already_posted_remote(pid):
    """Prüft posted.json auf GitHub (aktueller Stand), damit parallele Läufe nicht doppelt posten."""
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        return False
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}/contents/posted.json",
                                     headers={"Accept": "application/vnd.github.raw"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return pid in json.load(r)
    except Exception as e:
        log(f"Hinweis: posted.json auf GitHub nicht lesbar ({e})")
        return False


def resolve_user():
    """Liefert die Instagram-Konto-ID. Reihenfolge: Secret IG_USER_ID, dann automatisch."""
    uid = os.environ.get("IG_USER_ID", "").strip()
    if uid:
        return uid
    if not FB:
        u = call("GET", "me", fields="user_id,username")
        log(f"Konto: @{u.get('username')}")
        return u["user_id"]
    # Facebook-Token: Instagram-Konto über die verknüpfte Facebook-Seite finden
    pages = call("GET", "me/accounts", fields="name,instagram_business_account{id,username}").get("data", [])
    for pg in pages:
        ig = pg.get("instagram_business_account")
        if ig:
            log(f"Konto: @{ig.get('username')} (über Seite {pg.get('name')})")
            return ig["id"]
    raise SystemExit("Kein Instagram-Konto gefunden. Secret IG_USER_ID setzen oder Instagram mit einer Facebook-Seite verknüpfen.")


def main():
    schedule = json.load(open(SCHEDULE, encoding="utf-8"))
    posted = json.load(open(POSTED, encoding="utf-8")) if os.path.exists(POSTED) else {}
    now = datetime.now(timezone.utc)

    only = os.environ.get("POST_ID")
    if only:
        due = [p for p in schedule if p["id"] == only]
        if not due:
            raise SystemExit(f"Beitrag {only} nicht in schedule.json")
        if only in posted and os.environ.get("FORCE") != "1":
            log(f"{only} ist schon gepostet ({posted[only]['posted_at']}), nichts zu tun.")
            return
    else:
        due = [p for p in schedule
               if p["id"] not in posted and datetime.fromisoformat(p["when"]) <= now + EARLY]
        due.sort(key=lambda p: p["when"])
    if not due:
        nxt = sorted((p for p in schedule if p["id"] not in posted), key=lambda p: p["when"])
        log("Nichts fällig." + (f" Nächster Beitrag: {nxt[0]['id']} am {nxt[0]['when']}" if nxt else " Zeitplan leer."))
        return

    post = due[0]  # höchstens ein Beitrag pro Lauf
    log(f"Fällig: {post['id']} ({post['type']}, {post['when']})")
    wait = (datetime.fromisoformat(post["when"]) - datetime.now(timezone.utc)).total_seconds()
    if not only and wait > 0 and not DRY:
        log(f"Warte {int(wait // 60)} Min. bis zum Termin")
        time.sleep(wait)
        now = datetime.now(timezone.utc)
    if already_posted_remote(post["id"]):
        log(f"{post['id']} wurde inzwischen von einem anderen Lauf gepostet, nichts zu tun.")
        return
    missing = [m for m in post["media"] if not reachable(f"{BASE}/{m}")]
    if missing:
        log(f"Medien noch nicht erreichbar, nächster Lauf versucht es erneut: {missing}")
        sys.exit(0 if not only else 1)
    if DRY:
        log("DRY_RUN: würde posten mit Caption:\n" + post["caption"])
        return
    if not TOKEN:
        raise SystemExit("IG_ACCESS_TOKEN fehlt")

    uid = resolve_user()
    media_id = publish(uid, post)
    posted[post["id"]] = {"media_id": media_id, "posted_at": now.isoformat(timespec="seconds")}
    json.dump(posted, open(POSTED, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    log(f"Gepostet: {post['id']} → Media-ID {media_id}")


if __name__ == "__main__":
    main()
