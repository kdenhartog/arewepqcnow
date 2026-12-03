"""Static site builder: data/*.json + site/templates.py -> _site/."""

import argparse
import json
import shutil

from datetime import date

from web.templates import index_page, timeline_page


def render_index(latest: dict) -> str:
    return index_page(latest)


def render_timeline(entries: list, now) -> str:
    return timeline_page(entries, now)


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
    os.makedirs(args.site_dir, exist_ok=True)
    with open(f"{args.site_dir}/index.html", "w") as f:
        f.write(render_index(latest))
    ann_path = "data/announcements.json"
    if os.path.exists(ann_path):
        entries = json.load(open(ann_path))
        entries.sort(key=lambda e: e.get("date", ""), reverse=True)
        with open(f"{args.site_dir}/timeline.html", "w") as f:
            f.write(render_timeline(entries, now=date.today()))
    shutil.copy("web/style.css", f"{args.site_dir}/style.css")
    print(f"built {args.site_dir}/index.html ({latest['summary']['tested']} sites, "
          f"{latest['summary']['pq_anchored']} PQ)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
