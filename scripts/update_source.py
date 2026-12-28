#!/usr/bin/env python3
import io, json, os, plistlib, re, time, zipfile
from datetime import datetime, timezone
from pathlib import Path
import requests
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "apps.json"
ICON_DIR = ROOT / "icons"
API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com/heyyypan/iOS-Open-Source-Sources/main"
# Rolling LiveContainer update tag: refresh on every run; checked manually 2026-12-27.
APPS = [
    {"repo":"LinkPass888/AirBeep","name":"AirBeep","developer":"LinkPass888","description":"自定义录音提示音工具。","icon_url":"https://raw.githubusercontent.com/heyyypan/iOS-Open-Source-Sources/main/icons/airbeep.png"},
    {"repo":"huami1314/Facet","name":"Facet","developer":"huami1314","description":"iOS 钱包卡面、状态栏与系统自定义工具。","icon_url":"https://raw.githubusercontent.com/heyyypan/iOS-Open-Source-Sources/main/icons/facet.png"},
    {"repo":"hseons/WQManager","name":"WQManager","developer":"hseons","description":"iOS 应用数据管理、备份与缓存清理工具。","icon_url":"https://raw.githubusercontent.com/heyyypan/iOS-Open-Source-Sources/main/icons/wqmanager.png"},
    {"repo":"Yoroin/GlobalRefresh-PiP","name":"全局高刷","developer":"Yoroin","description":"基于 iOS 画中画的悬浮窗工具，可辅助部分 ProMotion 设备获得更高刷新率表现。","subtitle":"全局高刷悬浮窗","developer_website":"https://github.com/Yoroin/GlobalRefresh-PiP","icon_url":"https://raw.githubusercontent.com/Yoroin/GlobalRefresh-PiP/master/assets/app-icon.png"},
    {"repo":"Mikasa-san/Samae","name":"Samae","developer":"Mikasa-san","description":"iOS 系统自定义工具箱，包含图标主题、壁纸、状态栏、系统设置与设备个性化功能。","subtitle":"iOS 系统自定义工具箱。","developer_website":"https://github.com/Mikasa-san/Samae","icon_url":"https://raw.githubusercontent.com/Mikasa-san/Samae/main/docs/icon-rounded.png"},
    {"repo":"iiranlin/CatLoc","name":"CatLoc","developer":"iiranlin","description":"iPhone 本机定位工具，整合外设定位、虚拟定位与内置回环隧道。","subtitle":"外设定位、虚拟定位与内置隧道。","developer_website":"https://github.com/iiranlin/CatLoc","icon_url":"https://raw.githubusercontent.com/heyyypan/iOS-Open-Source-Sources/main/icons/catloc.png"},
    {"repo":"copymuse/iReloc","name":"iReloc","developer":"copymuse","description":"iPhone 与 iPad 本机虚拟外设定位模拟工具，支持地图选点、轨迹模拟与快捷指令。","subtitle":"本机虚拟外设定位模拟工具。","developer_website":"https://github.com/copymuse/iReloc","icon_url":"https://raw.githubusercontent.com/copymuse/iReloc/main/docs/icon.png"},
    {"repo":"wozofa-ship-it/LiveContainer-zh","name":"LiveContainer第三方修改版","developer":"wozofa-ship-it","description":"LiveContainer 第三方中文修改版，可在容器内运行 iOS 应用。注意：第三方构建可能访问容器内应用数据及钥匙串信息，请确认来源可信后使用。","subtitle":"LiveContainer 第三方中文修改版。","developer_website":"https://github.com/wozofa-ship-it/LiveContainer-zh","icon_url":"https://raw.githubusercontent.com/wozofa-ship-it/LiveContainer-zh/update/screenshots/livecontainer_icon.png","release_tag":"update","preferred_asset":"LiveContainer.ipa","expected_bundle_id":"com.kdt.livecontainer","critical":True,"icon_filename":"livecontainer-third-party.png"},
]
S = requests.Session()
S.headers.update({"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","Cache-Control":"no-cache","User-Agent":"iOS-Open-Source-Sources-Updater"})
if os.getenv("GITHUB_TOKEN"):
    S.headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]

def get_json(url):
    last_error = None
    for attempt in range(4):
        try:
            r=S.get(url,timeout=60)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            last_error = e
            if attempt == 3: raise
            delay = min(2 ** attempt, 8)
            print(f"Retrying GitHub API request in {delay}s ({attempt + 1}/3): {e}")
            time.sleep(delay)
    raise last_error

def download_ipa(asset):
    expected_size = asset.get("size")
    last_error = None
    for attempt in range(4):
        try:
            r = S.get(asset["browser_download_url"], timeout=180, headers={"Cache-Control":"no-cache"})
            r.raise_for_status()
            data = r.content
            if not data.startswith(b"PK"):
                raise RuntimeError("downloaded asset is not a ZIP/IPA")
            if expected_size and len(data) != expected_size:
                raise RuntimeError(f"IPA size mismatch: expected {expected_size}, received {len(data)}")
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                bad = z.testzip()
                if bad:
                    raise RuntimeError(f"corrupt IPA archive entry: {bad}")
            return data
        except (requests.RequestException, zipfile.BadZipFile, RuntimeError) as e:
            last_error = e
            if attempt == 3: raise
            delay = min(2 ** attempt, 8)
            print(f"Retrying IPA download in {delay}s ({attempt + 1}/3): {e}")
            time.sleep(delay)
    raise last_error

def write_step_summary(rows):
    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if not summary:
        return
    lines = ["## iOS 应用订阅源更新检查", "", "| 应用 | 检查结果 | 上游 Release | IPA 文件 | 发布时间 |", "|---|---|---|---|---|"]
    for row in rows:
        lines.append("| " + " | ".join(str(row.get(k, "—")).replace("|", "\\|").replace("\n", " ") for k in ("app", "status", "release", "asset", "published")) + " |")
    with open(summary, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

def safe_icon_name(name):
    return re.sub(r"[^a-z0-9-]+","-",name.lower()).strip("-")

def extract_app_icon(z, app_root, info):
    icon_files=[]
    primary=info.get("CFBundleIcons",{}).get("CFBundlePrimaryIcon",{})
    icon_files += primary.get("CFBundleIconFiles",[]) or []
    icon_files += info.get("CFBundleIconFiles",[]) or []
    candidates=[]
    names=z.namelist()
    for base in icon_files:
        for n in names:
            if n.startswith(app_root) and (n.rsplit("/",1)[-1] == base or n.rsplit("/",1)[-1].startswith(base+"@")) and n.lower().endswith(".png"):
                candidates.append(n)
    if not candidates:
        return None
    best=None
    for path in dict.fromkeys(candidates):
        try:
            raw=z.read(path)
            with Image.open(io.BytesIO(raw)) as im:
                score=im.width*im.height
                if best is None or score>best[0]:
                    best=(score,raw)
        except Exception:
            continue
    return best[1] if best else None

def inspect_latest(cfg):
    # A configured release_tag may intentionally point to a rolling/nightly
    # prerelease (e.g. the "update" tag); otherwise track the latest stable IPA.
    if cfg.get("release_tag"):
        rel=get_json(f"{API}/repos/{cfg['repo']}/releases/tags/{cfg['release_tag']}")
        if rel.get("draft"):
            raise RuntimeError("configured release is a draft")
        assets=[a for a in rel.get("assets",[]) if a.get("name","").lower().endswith(".ipa")]
    else:
        # Search recent stable releases instead of relying only on /releases/latest.
        # Some projects publish release notes before the IPA asset is attached.
        releases=get_json(f"{API}/repos/{cfg['repo']}/releases?per_page=20")
        rel=None
        assets=[]
        for candidate in releases:
            if candidate.get("draft") or candidate.get("prerelease"):
                continue
            candidate_assets=[a for a in candidate.get("assets",[]) if a.get("name","").lower().endswith(".ipa")]
            if candidate_assets:
                rel=candidate
                assets=candidate_assets
                break
    if rel is None:
        raise RuntimeError("no recent stable release with an IPA asset")
    preferred=cfg.get("preferred_asset","").lower()
    if preferred:
        matches=[a for a in assets if a.get("name","").lower() == preferred]
        if not matches:
            raise RuntimeError(f"required IPA asset not found: {cfg['preferred_asset']}; available: {', '.join(a.get('name','') for a in assets)}")
        asset=matches[0]
    else:
        assets.sort(key=lambda a:("unsigned" not in a["name"].lower(), a["name"].lower()))
        asset=assets[0]
    data=download_ipa(asset)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        paths=[n for n in z.namelist() if n.startswith("Payload/") and n.endswith(".app/Info.plist") and ".appex/" not in n]
        if not paths: raise RuntimeError("IPA has no main app Info.plist")
        info_path=sorted(paths,key=lambda p:(p.count("/"),p))[0]
        info=plistlib.loads(z.read(info_path))
        icon=extract_app_icon(z,info_path.rsplit("/",1)[0]+"/",info)
    keys=("CFBundleIdentifier","CFBundleShortVersionString","CFBundleVersion")
    if any(not info.get(k) for k in keys): raise RuntimeError("IPA Info.plist lacks bundle/version/build metadata")
    expected_bundle=cfg.get("expected_bundle_id")
    if expected_bundle and info["CFBundleIdentifier"] != expected_bundle:
        raise RuntimeError(f"unexpected Bundle ID: {info['CFBundleIdentifier']} (expected {expected_bundle})")
    return rel,asset,info,icon

def main():
    ICON_DIR.mkdir(exist_ok=True)
    old={}
    if OUTPUT.exists():
        try: old={a.get("name"):a for a in json.loads(OUTPUT.read_text()).get("apps",[])}
        except Exception: pass
    apps=[]
    failures=[]
    critical_failures=[]
    summary_rows=[]
    for cfg in APPS:
        try:
            rel,asset,info,icon=inspect_latest(cfg)
            if icon:
                (ICON_DIR / cfg.get("icon_filename", safe_icon_name(cfg["name"]) + ".png")).write_bytes(icon)
            v={
                "version":str(info["CFBundleShortVersionString"]),
                "buildVersion":str(info["CFBundleVersion"]),
                "date":rel.get("published_at") or datetime.now(timezone.utc).isoformat(),
                "downloadURL":asset["browser_download_url"],
                "size":asset["size"],
                "localizedDescription":(rel.get("body") or cfg["description"])[:12000],
            }
            if info.get("MinimumOSVersion"): v["minOSVersion"]=str(info["MinimumOSVersion"])
            app={
                "name":cfg["name"],
                "bundleIdentifier":info["CFBundleIdentifier"],
                "developerName":cfg["developer"],
                "subtitle":cfg.get("subtitle",cfg["description"]),
                "localizedDescription":cfg["description"],
                "tintColor":"5A8DEE",
                "iconURL":cfg["icon_url"],
                **({"developerWebsite":cfg["developer_website"]} if cfg.get("developer_website") else {}),
                "versions":[v],
            }
            apps.append(app)
            print(f"OK {cfg['name']}: tag={rel.get('tag_name')} release={rel.get('name')} published={rel.get('published_at')} asset={asset['name']} -> {v['version']} ({v['buildVersion']}) {info['CFBundleIdentifier']}")
            summary_rows.append({"app":cfg["name"],"status":"成功："+v["version"],"release":rel.get("name") or rel.get("tag_name"),"asset":asset["name"],"published":rel.get("published_at")})
        except Exception as e:
            message=f"{cfg['name']} ({cfg['repo']}): {e}"
            print(f"::warning::Could not update {message}")
            summary_rows.append({"app":cfg["name"],"status":"失败（保留旧版本）","release":"—","asset":str(e),"published":"—"})
            if cfg.get("critical"):
                critical_failures.append(message)
            if cfg["name"] in old: apps.append(old[cfg["name"]])
            else: failures.append(cfg["repo"])
    if failures: raise RuntimeError("No verified IPA or previous entry for: "+", ".join(failures))
    source={
        "name":"iOS 开源 APP 订阅源",
        "identifier":"heyyypan.ios-open-source-sources",
        "subtitle":"精选开源 iOS 应用，自动跟踪官方 GitHub 更新。",
        "description":"收录 AirBeep、Facet、WQManager、全局高刷、Samae、CatLoc、iReloc 和 LiveContainer 第三方修改版。",
        "website":"https://github.com/heyyypan/iOS-Open-Source-Sources",
        "iconURL":f"{RAW}/icons/source.png",
        "apps":apps,
    }
    OUTPUT.write_text(json.dumps(source,ensure_ascii=False,indent=2)+"\n")
    write_step_summary(summary_rows)
    if critical_failures:
        raise RuntimeError("Critical source check failed: " + "; ".join(critical_failures))

if __name__=="__main__": main()
