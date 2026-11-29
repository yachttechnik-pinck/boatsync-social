#!/usr/bin/env python3
"""Zeigt, was der Token kann: Art, Ablauf, Berechtigungen, gefundene Instagram-Konten. Gibt den Token nie aus."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

V = os.environ.get("IG_API_VERSION", "v22.0")
tok = os.environ.get("IG_ACCESS_TOKEN", "")
if not tok:
    sys.exit("IG_ACCESS_TOKEN fehlt")
fb = tok.startswith("EAA")
base = f"https://graph.facebook.com/{V}" if fb else f"https://graph.instagram.com/{V}"


def get(path, **q):
    q["access_token"] = tok
    try:
        with urllib.request.urlopen(f"{base}/{path}?" + urllib.parse.urlencode(q), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"FEHLER": e.code, "antwort": e.read().decode(errors="replace")[:400]}


def ts(x):
    return "nie" if not x else datetime.fromtimestamp(x, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


print("Token-Art:", "Facebook/Unified (EAA…)" if fb else "Instagram-Login (IG…)")
if fb:
    app_id, sec = os.environ.get("META_APP_ID"), os.environ.get("META_APP_SECRET")
    at = f"{app_id}|{sec}" if app_id and sec else tok
    q = {"input_token": tok, "access_token": at}
    try:
        with urllib.request.urlopen(f"{base}/debug_token?" + urllib.parse.urlencode(q), timeout=60) as r:
            d = json.load(r).get("data", {})
    except urllib.error.HTTPError as e:
        d = {"FEHLER": e.read().decode(errors="replace")[:300]}
    print("debug_token:", {k: v for k, v in d.items() if k not in ("app_id",)} if "FEHLER" not in d else d)
    if "expires_at" in d:
        print("läuft ab:", ts(d.get("expires_at")), "| Datenzugriff bis:", ts(d.get("data_access_expires_at")))
    print("me:", get("me", fields="id,name"))
    for path, f in [("me/accounts", "name,instagram_business_account{id,username}"),
                    ("me/businesses", "id,name"),
                    ("me/instagram_accounts", "id,username"),
                    ("me", "instagram_business_account{id,username}")]:
        print(path, "→", json.dumps(get(path, fields=f), ensure_ascii=False)[:500])
    for g in d.get("granular_scopes", []) if isinstance(d, dict) else []:
        for tid in g.get("target_ids", []):
            print("Ziel", g.get("scope"), tid, "→", json.dumps(get(tid, fields="id,username,name"), ensure_ascii=False)[:300])
    uid = os.environ.get("IG_USER_ID", "").strip()
    print("IG_USER_ID:", ("→ " + json.dumps(get(uid, fields="id,username,media_count"), ensure_ascii=False)) if uid else "nicht gesetzt")
else:
    print("me:", get("me", fields="user_id,username,account_type"))
