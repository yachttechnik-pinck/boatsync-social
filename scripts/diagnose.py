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
    d = get("debug_token", input_token=tok).get("data", {})
    print("Gültig:", d.get("is_valid"), "| läuft ab:", ts(d.get("expires_at")), "| Datenzugriff bis:", ts(d.get("data_access_expires_at")))
    print("Typ:", d.get("type"), "| Berechtigungen:", ", ".join(d.get("scopes", [])))
    for g in d.get("granular_scopes", []):
        print("  ", g.get("scope"), "→ IDs:", ", ".join(g.get("target_ids", [])))
    print("me:", get("me", fields="id,name"))
    print("Seiten:", json.dumps(get("me/accounts", fields="name,instagram_business_account{id,username}"), ensure_ascii=False))
else:
    print("me:", get("me", fields="user_id,username,account_type"))
