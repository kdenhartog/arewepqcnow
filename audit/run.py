"""Audit orchestration: capture chains, identify roots, persist latest.json (fail-soft)."""

import argparse
import concurrent.futures as cf
import json
import sys
from datetime import datetime, timezone

from .capture import capture_chain
from .classify import is_pq_signature
from .domains import INDEX_URL, dedupe_domains, fetch_crux_domains, http_get, load_ownership
from .roots import find_root

MIN_SUCCESSFUL = 50
BUNDLE_URL = "https://curl.se/ca/cacert.pem"


def _as_of() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_audit(domains: list[str], ownership: list, bundle: dict,
              capture_fn=capture_chain) -> dict:
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        captures = list(ex.map(lambda h: capture_fn(h), domains))

    sites, untestable, unverified = [], [], []
    root_counter: dict[tuple, int] = {}
    for cap in captures:
        host = cap["host"]
        if cap.get("status") != "ok":
            untestable.append(host)
            continue
        leaf_fp = cap.get("leaf_sha256")
        row = {
            "domain": host,
            "org": None,
            "root_cn": None, "root_org": None, "root_sigalg": None,
            "pq": False,
            "ct_url": f"https://crt.sh/?q={leaf_fp}" if leaf_fp else None,
        }
        from .domains import org_for
        row["org"] = org_for(host, ownership)
        root = find_root(
            [cap.get("last_issuer_dn") or "", cap.get("leaf_issuer_dn") or "", cap.get("last_subject_dn") or ""],
            bundle,
        )
        if root:
            row.update(root_cn=root["cn"], root_org=root["org"], root_sigalg=root["sigalg"],
                       pq=is_pq_signature(root["sigalg"]))
            key = (root["cn"], root["org"], root["sigalg"])
            root_counter[key] = root_counter.get(key, 0) + 1
        else:
            row.update(unverified=True,
                       issuer_dn=cap.get("leaf_issuer_dn") or cap.get("last_issuer_dn") or "?")
            unverified.append(host)
        sites.append(row)

    top_roots = [{"cn": k[0], "org": k[1], "sigalg": k[2], "sites": v}
                 for k, v in sorted(root_counter.items(), key=lambda kv: -kv[1])]
    return {
        "as_of": _as_of(),
        "source": {"name": "CrUX top domains", "url": INDEX_URL},
        "summary": {
            "tested": len(sites),
            "pq_anchored": sum(1 for r in sites if r["pq"]),
            "untestable": untestable,
            "unverified_anchors": unverified,
            "distinct_roots": len(root_counter),
            "top_roots": top_roots,
        },
        "sites": sites,
    }


def write_latest(result: dict, path: str) -> bool:
    if result["summary"]["tested"] < MIN_SUCCESSFUL:
        return False
    import os, tempfile
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", text=True)
    with os.fdopen(fd, "w") as f:
        json.dump(result, f, indent=1)
    os.replace(tmp, path)
    return True


def write_status(ok: bool, tested: int, path: str) -> None:
    with open(path, "w") as f:
        json.dump({"ok": ok, "as_of": _as_of(), "tested": tested}, f)


def _load_bundle(cache_path: str) -> dict:
    from .roots import parse_bundle
    import os
    if os.path.exists(cache_path):
        pem = open(cache_path).read()
    else:
        pem = http_get(BUNDLE_URL).decode("utf-8", "replace")
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        with open(cache_path, "w") as f:
            f.write(pem)
    return parse_bundle(pem)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="audit.run")
    ap.add_argument("--limit", type=int, default=140)
    ap.add_argument("--out", default="data/latest.json")
    ap.add_argument("--ownership", default="data/ownership.json")
    ap.add_argument("--bundle-cache", default="data/cache/cacert.pem")
    ap.add_argument("--status-out", default="data/audit-status.json")
    args = ap.parse_args(argv)

    try:
        ownership = load_ownership(args.ownership)
        bundle = _load_bundle(args.bundle_cache)
        domains = dedupe_domains(fetch_crux_domains(args.limit), ownership)
    except Exception as e:
        write_status(False, 0, args.status_out)
        print(f"audit fetch failed: {e}; latest.json left untouched", file=sys.stderr)
        return 1
    print(f"auditing {len(domains)} domains", file=sys.stderr)
    result = run_audit(domains, ownership, bundle, capture_fn=capture_chain)
    write_status(True, result["summary"]["tested"], args.status_out)
    if not write_latest(result, args.out):
        write_status(False, result["summary"]["tested"], args.status_out)
        print(f"FAIL-SOFT: only {result['summary']['tested']} captures (< {MIN_SUCCESSFUL}); "
              f"{args.out} left untouched", file=sys.stderr)
        return 1
    s = result["summary"]
    print(f"tested={s['tested']} pq_anchored={s['pq_anchored']} distinct_roots={s['distinct_roots']} "
          f"untestable={len(s['untestable'])} unverified={len(s['unverified_anchors'])}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
