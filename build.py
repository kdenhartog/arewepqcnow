"""Static site builder: data/*.json + site/templates.py -> _site/."""

import argparse
import json
import os
import shutil
import urllib.parse

from web.templates import index_page, timeline_page


def _looks_like_image(data: bytes) -> bool:
    if data.startswith((b"\x00\x00\x01\x00", b"\x89PNG\r\n", b"GIF8", b"\xff\xd8")):
        return True
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return True
    return data.lstrip()[:1] == b"<"  # SVG or XML


def fetch_icons(hosts: set, site_dir: str) -> dict:
    """Download favicon.ico per cited host into <site>/img; best-effort, offline-safe."""
    import gzip
    import re
    import urllib.request

    icons = {}
    shutil.rmtree(f"{site_dir}/img", ignore_errors=True)
    if not hosts:
        return icons
    os.makedirs(f"{site_dir}/img", exist_ok=True)
    for raw in sorted(hosts):
        host = str(raw).lower().removeprefix("www.")
        if not host:
            continue
        safe = re.sub(r"[^a-z0-9.-]", "", host)
        try:
            req = urllib.request.Request(f"https://{host}/favicon.ico",
                                         headers={"User-Agent": "pq-root-watch-builder"})
            data = urllib.request.urlopen(req, timeout=10).read()
        except Exception:
            continue
        if data[:2] == b"\x1f\x8b":  # some hosts force gzip; urllib does not decode
            try:
                data = gzip.decompress(data)
            except OSError:
                continue
        if len(data) > 64 and _looks_like_image(data):
            with open(f"{site_dir}/img/{safe}", "wb") as f:
                f.write(data)
            icons[host] = safe
    return icons


def render_index(latest: dict, icons=None) -> str:
    return index_page(latest, icons)


def render_timeline(entries: list, roadmap=None, icons=None) -> str:
    return timeline_page(entries, roadmap=roadmap, icons=icons)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="build")
    ap.add_argument("--data", default="data/latest.json")
    ap.add_argument("--site-dir", default="_site")
    args = ap.parse_args(argv)
    latest = json.load(open(args.data))
    import os
    status = None
    if os.path.exists("data/audit-status.json"):
        status = json.load(open("data/audit-status.json"))
        latest["audit_status"] = status
    if os.path.exists("data/root-status.json"):
        latest["root_status"] = json.load(open("data/root-status.json"))
    if os.path.exists("data/browsers.json"):
        latest["browsers"] = json.load(open("data/browsers.json"))
    roadmap = None
    if os.path.exists("data/roadmap.json"):
        roadmap = json.load(open("data/roadmap.json"))
    hosts = set()
    for b in latest.get("browsers") or []:
        if b.get("citation_url"):
            hosts.add(urllib.parse.urlsplit(str(b["citation_url"])).netloc)
    for st in latest.get("root_status") or []:
        if st.get("citation_url"):
            hosts.add(urllib.parse.urlsplit(str(st["citation_url"])).netloc)
    icons = fetch_icons(hosts, args.site_dir)
    os.makedirs(args.site_dir, exist_ok=True)
    with open(f"{args.site_dir}/index.html", "w") as f:
        f.write(render_index(latest, icons))
    ann_path = "data/announcements.json"
    if os.path.exists(ann_path):
        entries = json.load(open(ann_path))
        entries.sort(key=lambda e: e.get("date", ""), reverse=True)
        with open(f"{args.site_dir}/timeline.html", "w") as f:
            f.write(render_timeline(entries, roadmap=roadmap, icons=icons))
    shutil.copy("web/style.css", f"{args.site_dir}/style.css")
    if os.path.isdir("web/fonts"):
        shutil.copytree("web/fonts", f"{args.site_dir}/fonts", dirs_exist_ok=True)
    if os.path.exists("CNAME"):
        shutil.copy("CNAME", args.site_dir)
    print(f"built {args.site_dir}/index.html ({latest['summary']['tested']} sites, "
          f"{latest['summary']['pq_anchored']} PQ)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
