#!/usr/bin/env python3
import io, json, os, plistlib, zipfile
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "apps.json"
API = "https://api.github.com"
APPS = [
    {"repo":"LinkPass888/AirBeep","name":"AirBeep","developer":"LinkPass888","description":"Custom recording beep utility."},
    {"repo":"huami1314/Facet","name":"Facet","developer":"huami1314","description":"iOS Wallet card face, status bar and system customization utility."},
    {"repo":"hseons/WQManager","name":"WQManager","developer":"hseons","description":"iOS app data manager, backup tool and cache cleaner."},
]
S = requests.Session()
S.headers.update({"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
if os.getenv("GITHUB_TOKEN"):
    S.headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]

def get_json(url):
    r=S.get(url,timeout=60); r.raise_for_status(); return r.json()

def inspect_latest(cfg):
    rel=get_json(f"{API}/repos/{cfg['repo']}/releases/latest")
    if rel.get("draft") or rel.get("prerelease"):
        raise RuntimeError("latest release is not stable")
    assets=[a for a in rel.get("assets",[]) if a.get("name","").lower().endswith(".ipa")]
    if not assets: raise RuntimeError("latest stable release has no IPA asset")
    assets.sort(key=lambda a:("unsigned" not in a["name"].lower(),a["name"].lower()))
    asset=assets[0]
    r=S.get(asset["browser_download_url"],timeout=180); r.raise_for_status()
    data=r.content
    if not data.startswith(b"PK"): raise RuntimeError("asset is not a valid ZIP/IPA")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        paths=[n for n in z.namelist() if n.startswith("Payload/") and n.endswith(".app/Info.plist") and ".appex/" not in n]
        if not paths: raise RuntimeError("IPA has no main app Info.plist")
        info=plistlib.loads(z.read(sorted(paths,key=lambda p:(p.count("/"),p))[0]))
    keys=("CFBundleIdentifier","CFBundleShortVersionString","CFBundleVersion")
    if any(not info.get(k) for k in keys): raise RuntimeError("IPA Info.plist lacks bundle/version/build metadata")
    return rel,asset,info

def main():
    old={}
    if OUTPUT.exists():
        try: old={a.get("name"):a for a in json.loads(OUTPUT.read_text()).get("apps",[])}
        except Exception: pass
    apps=[]
    failures=[]
    for cfg in APPS:
        try:
            rel,asset,info=inspect_latest(cfg)
            v={
                "version":str(info["CFBundleShortVersionString"]),
                "buildVersion":str(info["CFBundleVersion"]),
                "date":rel.get("published_at") or datetime.now(timezone.utc).isoformat(),
                "downloadURL":asset["browser_download_url"],
                "size":asset["size"],
                "localizedDescription":(rel.get("body") or cfg["description"])[:12000],
            }
            if info.get("MinimumOSVersion"): v["minOSVersion"]=str(info["MinimumOSVersion"])
            apps.append({
                "name":cfg["name"],
                "bundleIdentifier":info["CFBundleIdentifier"],
                "developerName":cfg["developer"],
                "subtitle":cfg["description"],
                "localizedDescription":cfg["description"],
                "tintColor":"5A8DEE",
                "versions":[v],
            })
            print(f"OK {cfg['name']}: {rel['tag_name']} -> {v['version']} ({v['buildVersion']}) {info['CFBundleIdentifier']}")
        except Exception as e:
            print(f"ERROR {cfg['repo']}: {e}")
            if cfg["name"] in old: apps.append(old[cfg["name"]])
            else: failures.append(cfg["repo"])
    if failures: raise RuntimeError("No verified IPA or previous entry for: "+", ".join(failures))
    source={
        "name":"iOS Open Source Apps",
        "subtitle":"Open-source iOS apps synced from official GitHub releases.",
        "description":"Automatically maintained AltStore / SideStore source.",
        "website":"https://github.com/heyyypan/iOS-Open-Source-Sources",
        "apps":apps,
    }
    OUTPUT.write_text(json.dumps(source,ensure_ascii=False,indent=2)+"\n")

if __name__=="__main__": main()
