"""Static site builder: data/*.json + site/templates.py -> _site/."""

import argparse
import json
import os
import shutil
import urllib.parse

from datetime import date

from web.templates import index_page, methodology_page, timeline_page


def fetch_icons(hosts: set, site_dir: str) -> dict:
    """Download favicon.ico per cited host into <site>/img; best-effort, offline-safe."""
    import re
    import urllib.request

    icons = {}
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
        if len(data) > 64:
            with open(f"{site_dir}/img/{safe}.ico", "wb") as f:
                f.write(data)
            icons[host] = safe
    return icons


def render_index(latest: dict, icons=None) -> str:
    return index_page(latest, icons)


def render_timeline(entries: list, now, roadmap=None, icons=None) -> str:
    return timeline_page(entries, now, roadmap, icons)


def render_methodology(latest: dict | None = None, status: dict | None = None) -> str:
    if latest is None:
        latest = json.load(open("data/latest.json"))
        import os
        if os.path.exists("data/audit-status.json"):
            status = json.load(open("data/audit-status.json"))
            latest.setdefault("audit_status", status)
    return methodology_page(latest, status)


def stale(last_reviewed, now: date) -> bool:
    """True when a curated entry is missing/invalid or older than 30 days."""
    if not last_reviewed:
        return True
    try:
        reviewed = date.fromisoformat(str(last_reviewed)[:10])
    except ValueError:
        return True
    return (now - reviewed).days > 30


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
            f.write(render_timeline(entries, now=date.today(), roadmap=roadmap, icons=icons))
    with open(f"{args.site_dir}/methodology.html", "w") as f:
        f.write(render_methodology(latest, status))
    shutil.copy("web/style.css", f"{args.site_dir}/style.css")
    print(f"built {args.site_dir}/index.html ({latest['summary']['tested']} sites, "
          f"{latest['summary']['pq_anchored']} PQ)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
