"""Static site builder: data/*.json + site/templates.py -> _site/."""

import argparse
import json
import shutil

from web.templates import index_page


def render_index(latest: dict) -> str:
    return index_page(latest)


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
    shutil.copy("web/style.css", f"{args.site_dir}/style.css")
    print(f"built {args.site_dir}/index.html ({latest['summary']['tested']} sites, "
          f"{latest['summary']['pq_anchored']} PQ)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
