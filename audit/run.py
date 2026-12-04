"""Audit orchestration: capture chains, identify roots, persist latest.json (fail-soft)."""

import argparse
import concurrent.futures as cf
import json
import sys
from datetime import datetime, timedelta, timezone

from .capture import capture_chain
from .classify import is_pq_signature
from .domains import (MAJESTIC_URL, dedupe_domains, drop_orgs, fetch_majestic_top,
                      http_get, load_ownership, normalize_origin, org_for)
from .roots import find_root

MIN_SUCCESSFUL = 50
SAMPLE_SIZE = 50          # published sample: first 50 unique-org, non-adult sites
RAW_FETCH_LIMIT = 2000    # Majestic walk depth: must cover every Radar-set domain
BUNDLE_URL = "https://curl.se/ca/cacert.pem"


def _as_of() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_committed_sample(path: str, max_age_days: int = 14) -> dict | None:
    """A committed traffic-ranked sample (e.g. SimilarWeb) if present and fresh."""
    import os
    if not os.path.exists(path):
        return None
    try:
        sample = json.load(open(path))
        fetched = datetime.fromisoformat(sample["fetched_at"])
        age = datetime.now(timezone.utc) - fetched
        if age > timedelta(days=max_age_days):
            return None
        if not sample.get("domains"):
            return None
        return sample
    except (KeyError, ValueError, json.JSONDecodeError):
        return None


def build_sample(sw_domains: list | None, radar_domains: list | None,
                 majestic_domains: list, ownership: list,
                 sample_size: int = SAMPLE_SIZE,
                 excluded_orgs: frozenset = frozenset({"(adult)", "(reserved)"})) -> tuple[list, list]:
    """Compose the audited sample: SimilarWeb seeds, Radar set + Majestic order fill.

    SimilarWeb ranks by visits but is capped at 50 (dedupes to ~33 orgs);
    Cloudflare Radar's top-500 set is deep but unordered; Majestic supplies the
    ordering. Kept sites: first per org (curated map) and per brand across TLDs.
    """
    kept = dedupe_domains(drop_orgs(sw_domains or [], ownership, excluded_orgs),
                          ownership)[:sample_size]
    sources = []
    if sw_domains:
        sources.append("SimilarWeb")
    fill_universe = None
    if radar_domains is not None:
        fill_universe = {normalize_origin(d) for d in radar_domains} - {None}
        sources.append("Cloudflare Radar")
    seen_brands = {d.removeprefix("www.").split(".")[0] for d in kept}
    seen_orgs = {o for o in (org_for(d, ownership) for d in kept) if o}
    for d in majestic_domains or []:
        if len(kept) >= sample_size:
            break
        org = org_for(d, ownership)
        if org in excluded_orgs:
            continue
        brand = d.removeprefix("www.").split(".")[0]
        if (org and org in seen_orgs) or brand in seen_brands:
            continue
        if fill_universe is not None and d not in fill_universe:
            continue
        kept.append(d)
        seen_brands.add(brand)
        if org:
            seen_orgs.add(org)
    return kept, sources


def run_audit(domains: list[str], ownership: list, bundle: dict,
              capture_fn=capture_chain, source: dict | None = None) -> dict:
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        captures = list(ex.map(lambda h: capture_fn(h), domains))
    # One retry for transient capture failures (timeouts, reset connections) so
    # the denominator doesn't flap run to run; a site that fails twice stays failed.
    failed = [c["host"] for c in captures if c.get("status") != "ok"]
    if failed:
        for i, c in enumerate(captures):
            if c.get("status") != "ok":
                captures[i] = capture_fn(c["host"])

    sites, untestable, unverified = [], [], []
    root_counter: dict[tuple, int] = {}
    root_p256_hits: dict[tuple, int] = {}
    for cap in captures:
        host = cap["host"]
        if cap.get("status") != "ok":
            untestable.append(host)
            continue
        leaf_fp = cap.get("leaf_sha256")
        kem = cap.get("kem") or ""
        row = {
            "domain": host,
            "org": None,
            "root_cn": None, "root_org": None, "root_sigalg": None, "ca_p256": False,
            "pq": False, "kem": kem or None, "pq_kem": "MLKEM" in kem.upper(),
            "ct_url": f"https://crt.sh/?q={leaf_fp}" if leaf_fp else None,
        }
        from .domains import org_for
        row["org"] = org_for(host, ownership)
        # Chrome stops trusting ECDSA P-256 CA keys on 2027-03-15; its check is
        # chain-wide: every served cert after the leaf is a CA certificate.
        chain_ca_p256 = any(c.get("curve") == "P-256" for c in (cap.get("certs") or [])[1:])
        # Browser-accurate walk: stop at the first served certificate that is a
        # trust anchor (subject DN in bundle), else chase its AKI to a root SKI.
        root = None
        for cert in cap.get("certs") or []:
            root = find_root([cert.get("subject") or ""], bundle)
            if root is None:
                root = find_root([], bundle, keyid_candidates=[cert.get("aki") or ""])
            if root:
                break
        if root is None:  # legacy fallback: captures without per-cert data
            root = find_root(
                [cap.get("last_issuer_dn") or "", cap.get("leaf_issuer_dn") or "", cap.get("last_subject_dn") or ""],
                bundle,
                keyid_candidates=[cap.get("last_aki") or "", cap.get("leaf_aki") or ""],
            )
        if root:
            ca_p256 = bool(root.get("p256")) or chain_ca_p256
            row.update(root_cn=root["cn"], root_org=root["org"], root_sigalg=root["sigalg"],
                       pq=is_pq_signature(root["sigalg"]), ca_p256=ca_p256)
            key = (root["cn"], root["org"], root["sigalg"])
            root_counter[key] = root_counter.get(key, 0) + 1
            if ca_p256:
                root_p256_hits[key] = root_p256_hits.get(key, 0) + 1
        else:
            row.update(unverified=True,
                       issuer_dn=cap.get("leaf_issuer_dn") or cap.get("last_issuer_dn") or "?",
                       ca_p256=chain_ca_p256)
            unverified.append(host)
        sites.append(row)

    # A root row carries the P-256 sunset marker only when every observed chain
    # behind it is affected; per-site chips carry the partial cases.
    top_roots = [{"cn": k[0], "org": k[1], "sigalg": k[2], "p256": root_p256_hits.get(k, 0) == v, "sites": v}
                 for k, v in sorted(root_counter.items(), key=lambda kv: -kv[1])]
    return {
        "as_of": _as_of(),
        "source": source or {"name": "Majestic Million top domains", "url": MAJESTIC_URL},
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


def write_latest(result: dict, path: str, min_ok: int | None = None) -> bool:
    min_ok = MIN_SUCCESSFUL if min_ok is None else min_ok
    if result["summary"]["tested"] < min_ok:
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
    ap.add_argument("--limit", type=int, default=RAW_FETCH_LIMIT)
    ap.add_argument("--out", default="data/latest.json")
    ap.add_argument("--ownership", default="data/ownership.json")
    ap.add_argument("--bundle-cache", default="data/cache/cacert.pem")
    ap.add_argument("--status-out", default="data/audit-status.json")
    ap.add_argument("--sample", default="data/sample-similarweb.json")
    ap.add_argument("--radar-sample", default="data/sample-radar.json")
    args = ap.parse_args(argv)

    try:
        ownership = load_ownership(args.ownership)
        bundle = _load_bundle(args.bundle_cache)
        sw = load_committed_sample(args.sample)
        radar = load_committed_sample(args.radar_sample)
        majestic = fetch_majestic_top(args.limit)
        domains, src_names = build_sample(sw["domains"] if sw else None,
                                          radar["domains"] if radar else None,
                                          majestic, ownership)
        source = {"name": " + ".join(src_names) if src_names else "Majestic Million top domains",
                  "url": (sw or radar or {}).get("source_url", MAJESTIC_URL)}
    except Exception as e:
        write_status(False, 0, args.status_out)
        print(f"audit fetch failed: {e}; latest.json left untouched", file=sys.stderr)
        return 1
    print(f"auditing {len(domains)} domains", file=sys.stderr)
    result = run_audit(domains, ownership, bundle, capture_fn=capture_chain, source=source)
    floor = int(0.8 * len(domains))  # publish when ≥80% of the sample captured
    write_status(True, result["summary"]["tested"], args.status_out)
    if not write_latest(result, args.out, min_ok=floor):
        write_status(False, result["summary"]["tested"], args.status_out)
        print(f"FAIL-SOFT: only {result['summary']['tested']} captures (< floor {floor}); "
              f"{args.out} left untouched", file=sys.stderr)
        return 1
    s = result["summary"]
    print(f"tested={s['tested']} pq_anchored={s['pq_anchored']} distinct_roots={s['distinct_roots']} "
          f"untestable={len(s['untestable'])} unverified={len(s['unverified_anchors'])}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
