"""Domain list acquisition: CrUX top origins, IDNA normalization, org dedup."""

import gzip
import json
import re
import time
import urllib.request

MAJESTIC_URL = "https://downloads.majestic.com/majestic_million.csv"


def http_get(url: str, attempts: int = 3, backoff: float = 5.0) -> bytes:
    # GitHub API and Tranco-style endpoints rate-limit shared CI IPs; retry with backoff.
    last: Exception = RuntimeError("unreachable")
    for attempt in range(attempts):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "pq-root-watch/0.1"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:
            last = e
            if attempt < attempts - 1:
                time.sleep(backoff * (attempt + 1))
    raise last


def normalize_origin(origin: str) -> str | None:
    host = re.sub(r"^https?://", "", (origin or "").strip())
    host = host.split("/", 1)[0].split(":", 1)[0].strip().lower()
    if "." not in host:
        return None
    try:
        return host.encode("idna").decode("ascii")
    except (UnicodeError, ValueError):
        return None


def fetch_majestic_top(limit: int, url: str = MAJESTIC_URL, fetch=http_get) -> list[str]:
    """Top domains from the Majestic Million (ranked by linking subnets).

    The file is pre-ranked (global_rank,domain per line, no header); file order
    is the rank order. CrUX moved to bucketed ranks with no intra-bucket order,
    so it can no longer produce a true top-N.
    """
    domains: list[str] = []
    for line in fetch(url).decode("utf-8", "replace").strip().splitlines():
        parts = line.split(",")
        if parts and parts[0] == "GlobalRank":
            continue  # header
        host = normalize_origin(parts[2] if len(parts) > 2 else "")
        if host:
            domains.append(host)
            if len(domains) >= limit:
                break
    return domains


def load_ownership(path: str) -> list[tuple[str, str]]:
    """Read data/ownership.json ([{"match": regex, "org": name}, ...]) into tuples."""
    with open(path) as f:
        return [(e["match"], e["org"]) for e in json.load(f)]


def org_for(domain: str, ownership: list[tuple[str, str]]) -> str | None:
    for pattern, org in ownership:
        if re.search(pattern, domain):
            return org
    return None


def drop_orgs(domains: list[str], ownership: list[tuple[str, str]],
              excluded_orgs: set[str]) -> list[str]:
    """Drop domains whose mapped org is excluded (e.g. adult content)."""
    return [d for d in domains if org_for(d, ownership) not in excluded_orgs]


def dedupe_domains(domains: list[str], ownership: list[tuple[str, str]]) -> list[str]:
    seen_orgs: set[str] = set()
    seen_brands: set[str] = set()
    kept: list[str] = []
    for d in domains:
        org = org_for(d, ownership)
        brand = d.removeprefix("www.").split(".")[0]  # same brand across TLDs (nginx.org/nginx.com) = one org
        if org and org in seen_orgs:
            continue
        if brand in seen_brands:
            continue
        if org:
            seen_orgs.add(org)
        seen_brands.add(brand)
        kept.append(d)
    return kept
