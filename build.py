"""Static site builder: data/*.json + site/templates.py -> _site/."""

import argparse
import json
import os
import shutil

from web.templates import index_page, timeline_page


def render_index(latest: dict) -> str:
    return index_page(latest)


def render_timeline(entries: list, roadmap=None) -> str:
    return timeline_page(entries, roadmap=roadmap)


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
    os.makedirs(args.site_dir, exist_ok=True)
    with open(f"{args.site_dir}/index.html", "w") as f:
        f.write(render_index(latest))
    ann_path = "data/announcements.json"
    if os.path.exists(ann_path):
        entries = json.load(open(ann_path))
        entries.sort(key=lambda e: e.get("date", ""), reverse=True)
        with open(f"{args.site_dir}/timeline.html", "w") as f:
            f.write(render_timeline(entries, roadmap=roadmap))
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
