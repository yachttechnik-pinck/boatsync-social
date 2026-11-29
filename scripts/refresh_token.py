#!/usr/bin/env python3
"""Verlängert den Token und gibt den neuen Token aus (stdout). Der Workflow schreibt ihn ins Secret.
Instagram-Login-Token (IG...): ig_refresh_token, gilt danach wieder 60 Tage.
Facebook-/Unified-Token (EAA...): Tausch gegen langlebigen Token, braucht META_APP_ID und META_APP_SECRET.
Läuft der Token nie ab, wird nur geprüft, ob er gültig ist (keine Ausgabe)."""
import json, os, sys, urllib.error, urllib.parse, urllib.request

V = os.environ.get("IG_API_VERSION", "v22.0")
tok = os.environ.get("IG_ACCESS_TOKEN")
if not tok:
    sys.exit("IG_ACCESS_TOKEN fehlt")


def get(url, **q):
    try:
        with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(q), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Token-Erneuerung fehlgeschlagen ({e.code}): {e.read().decode(errors='replace')}")


if tok.startswith("EAA"):
    app_id, secret = os.environ.get("META_APP_ID"), os.environ.get("META_APP_SECRET")
    if not (app_id and secret):
        sys.exit("META_APP_ID oder META_APP_SECRET fehlt")
    info = get(f"https://graph.facebook.com/{V}/debug_token", input_token=tok,
               access_token=f"{app_id}|{secret}").get("data", {})
    if not info.get("is_valid"):
        sys.exit("Token ungültig. Neuen Token in der Meta-App erzeugen und Secret IG_ACCESS_TOKEN ersetzen.")
    if info.get("expires_at") == 0:
        print("Token gültig und läuft nicht ab, keine Erneuerung nötig", file=sys.stderr)
        sys.exit(0)  # keine Ausgabe = Secret bleibt unverändert
    d = get(f"https://graph.facebook.com/{V}/oauth/access_token", grant_type="fb_exchange_token",
            client_id=app_id, client_secret=secret, fb_exchange_token=tok)
else:
    d = get("https://graph.instagram.com/refresh_access_token", grant_type="ig_refresh_token", access_token=tok)
days = int(d.get("expires_in", 0)) // 86400
print(f"Token erneuert, gültig für {days} Tage" if days else "Token erneuert", file=sys.stderr)
print(d["access_token"])
