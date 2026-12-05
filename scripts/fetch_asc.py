#!/usr/bin/env python3
"""Holt App-Status, Builds und TestFlight-Zahlen aller Apps aus der App Store Connect API.

Env: ASC_ISSUER_ID, ASC_KEY_ID, ASC_PRIVATE_KEY (Inhalt der .p8-Datei).
Schreibt $OUT_DIR/latest.json ({rows, meta}) und $OUT_DIR/history.csv.
Im oeffentlichen Repo: nichts committen, Zahlen nicht ins Log schreiben.
Keine Namen oder E-Mails von Testern, nur Zahlen.
"""
import csv, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from collections import Counter
from datetime import datetime, timezone

import jwt  # PyJWT[crypto]

API = "https://api.appstoreconnect.apple.com"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.environ.get("OUT_DIR") or os.path.join(ROOT, "data")


def token():
    key = os.environ["ASC_PRIVATE_KEY"].replace("\\n", "\n").strip()
    now = int(time.time())
    return jwt.encode(
        {"iss": os.environ["ASC_ISSUER_ID"].strip(), "iat": now, "exp": now + 1000, "aud": "appstoreconnect-v1"},
        key, algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"].strip(), "typ": "JWT"},
    )


TOKEN = None


def get(path, params=None):
    url = path if path.startswith("http") else API + path
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params, safe="[],")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {TOKEN}"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")[:500]
            if e.code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(5 * (attempt + 1)); continue
            raise RuntimeError(f"{e.code} {path}: {body}") from None


def get_all(path, params=None, cap=2000):
    out, inc, doc = [], [], get(path, params)
    while True:
        out += doc.get("data", []); inc += doc.get("included", [])
        nxt = doc.get("links", {}).get("next")
        if not nxt or len(out) >= cap:
            return out, inc
        doc = get(nxt)


def soft(fn, warnings, label):
    try:
        return fn()
    except Exception as e:  # einzelne Bereiche duerfen fehlen, Rest laeuft weiter
        warnings.append(f"{label}: {e}")
        print(f"WARN {label}: {e}", file=sys.stderr)
        return None


def app_row(app, warnings):
    aid, a = app["id"], app["attributes"]
    row = {"app": a.get("name"), "bundleId": a.get("bundleId"), "appId": aid}

    # App-Store-Version (neueste)
    def versions():
        vs, _ = get_all(f"/v1/apps/{aid}/appStoreVersions", {
            "fields[appStoreVersions]": "versionString,platform,appStoreState,appVersionState,createdDate", "limit": 10})
        vs.sort(key=lambda v: v["attributes"].get("createdDate") or "", reverse=True)
        return vs
    vs = soft(versions, warnings, f"{row['app']} Store-Versionen") or []
    live = next((v for v in vs if v["attributes"].get("appStoreState") in ("READY_FOR_SALE", "READY_FOR_DISTRIBUTION")), None)
    cur = vs[0]["attributes"] if vs else {}
    row["storeVersion"] = cur.get("versionString")
    row["storeState"] = cur.get("appVersionState") or cur.get("appStoreState") or ("NOT_SUBMITTED" if not vs else None)
    row["liveVersion"] = live["attributes"].get("versionString") if live else None

    # Builds (neuester)
    def builds():
        return get("/v1/builds", {
            "filter[app]": aid, "sort": "-uploadedDate", "limit": 1,
            "fields[builds]": "version,uploadedDate,processingState,expired,preReleaseVersion,buildBetaDetail",
            "include": "preReleaseVersion,buildBetaDetail",
            "fields[preReleaseVersions]": "version",
            "fields[buildBetaDetails]": "internalBuildState,externalBuildState"})
    b = soft(builds, warnings, f"{row['app']} Builds")
    build_id = None
    if b and b.get("data"):
        bd = b["data"][0]; build_id = bd["id"]; ba = bd["attributes"]
        inc = {(i["type"], i["id"]): i["attributes"] for i in b.get("included", [])}
        rel = bd.get("relationships", {})
        pre = inc.get(("preReleaseVersions", (rel.get("preReleaseVersion", {}).get("data") or {}).get("id")), {})
        beta = inc.get(("buildBetaDetails", (rel.get("buildBetaDetail", {}).get("data") or {}).get("id")), {})
        row["latestBuild"] = f"{pre.get('version', '?')} ({ba.get('version')})"
        row["buildUploaded"] = (ba.get("uploadedDate") or "")[:10] or None
        row["buildState"] = "EXPIRED" if ba.get("expired") else ba.get("processingState")
        row["testflightInternal"] = beta.get("internalBuildState")
        row["testflightExternal"] = beta.get("externalBuildState")
    else:
        for k in ("latestBuild", "buildUploaded", "buildState", "testflightInternal", "testflightExternal"):
            row[k] = None

    # Tester (nur Zaehlung nach Status)
    def testers():
        ts, _ = get_all("/v1/betaTesters", {"filter[apps]": aid, "fields[betaTesters]": "state,inviteType", "limit": 200})
        return ts
    ts = soft(testers, warnings, f"{row['app']} Tester")
    if ts is not None:
        st = Counter(t["attributes"].get("state") for t in ts)
        row["testers"] = len(ts) - st.get("REVOKED", 0)
        row["testersInstalled"] = st.get("INSTALLED", 0)
        row["testersAccepted"] = st.get("ACCEPTED", 0)
        row["testersInvited"] = st.get("INVITED", 0)
        row["testersPublicLink"] = sum(1 for t in ts if t["attributes"].get("inviteType") == "PUBLIC_LINK")
    else:
        for k in ("testers", "testersInstalled", "testersAccepted", "testersInvited", "testersPublicLink"):
            row[k] = None

    # Nutzung der letzten 30 Tage je Tester
    def usage():
        doc = get(f"/v1/apps/{aid}/metrics/betaTesterUsages", {"groupBy": "betaTesters", "period": "P30D", "limit": 200})
        active = sessions = crashes = feedback = 0
        for item in doc.get("data", []):
            s = c = f = 0
            for dp in item.get("dataPoints", []):
                v = dp.get("values", {})
                s += v.get("sessionCount", 0) or 0; c += v.get("crashCount", 0) or 0; f += v.get("feedbackCount", 0) or 0
            active += 1 if s > 0 else 0; sessions += s; crashes += c; feedback += f
        return active, sessions, crashes, feedback
    u = soft(usage, warnings, f"{row['app']} Nutzung")
    row["active30d"], row["sessions30d"], row["crashes30d"], row["feedback30d"] = u if u else (None,) * 4

    # Installationen des neuesten Builds
    def build_usage():
        doc = get(f"/v1/builds/{build_id}/metrics/betaBuildUsages")
        tot = Counter()
        for item in doc.get("data", []):
            for dp in item.get("dataPoints", []):
                tot.update({k: v or 0 for k, v in dp.get("values", {}).items()})
        return tot.get("installCount", 0)
    row["buildInstalls"] = soft(build_usage, warnings, f"{row['app']} Build-Installationen") if build_id else None

    # Gruppen
    def groups():
        gs, _ = get_all("/v1/betaGroups", {"filter[app]": aid, "fields[betaGroups]": "isInternalGroup,publicLinkEnabled", "limit": 200})
        return gs
    gs = soft(groups, warnings, f"{row['app']} Gruppen")
    row["groups"] = len(gs) if gs is not None else None
    row["publicLink"] = any(g["attributes"].get("publicLinkEnabled") for g in gs) if gs else False

    row["storeDownloads"] = None  # folgt mit Verkaufs-/Analytics-Berichten
    return row


def main():
    global TOKEN
    TOKEN = token()
    warnings = []
    apps, _ = get_all("/v1/apps", {"fields[apps]": "name,bundleId", "limit": 200})
    rows = [app_row(a, warnings) for a in sorted(apps, key=lambda a: a["attributes"].get("name", "").lower())]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "latest.json"), "w") as f:
        json.dump({"rows": rows, "meta": [
            {"label": "Abgerufen", "value": now},
            {"label": "Quelle", "value": "App Store Connect API (Apps, Builds, TestFlight-Tester, Nutzungsmetriken)"},
            {"label": "Skript", "value": "github.com/yachttechnik-pinck/boatsync-social/blob/main/scripts/fetch_asc.py"},
            {"label": "Hinweise", "value": "; ".join(warnings) or "keine"},
        ]}, f, indent=1, ensure_ascii=False)
    hist = os.path.join(DATA, "history.csv")
    fields = ["date", "app", "testers", "testersInstalled", "active30d", "sessions30d", "buildInstalls", "storeDownloads"]
    today = now[:10]
    old = []
    if os.path.exists(hist):
        with open(hist) as f:
            old = [r for r in csv.DictReader(f) if r["date"] != today]
    with open(hist, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(old)
        for r in rows:
            w.writerow({"date": today, **{k: r.get(k) for k in fields if k != "date"}})
    print(f"{len(rows)} Apps, {len(warnings)} Hinweise")
    for wmsg in warnings:
        print("  -", wmsg)


if __name__ == "__main__":
    main()
