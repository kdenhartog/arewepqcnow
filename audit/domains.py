"""Domain list acquisition: CrUX top origins, IDNA normalization, org dedup."""

import gzip
import json
import re
import time
import urllib.request

INDEX_URL = "https://api.github.com/repos/zakird/crux-top-lists/contents/data/global"
RAW_BASE = "https://raw.githubusercontent.com/zakird/crux-top-lists/main/data/global"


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


def fetch_crux_domains(limit: int, index_url: str = INDEX_URL, fetch=http_get) -> list[str]:
    entries = json.loads(fetch(index_url).decode())
    files = sorted(e["name"] for e in entries if e["name"].endswith(".csv.gz"))
    if not files:
        raise ValueError("no CrUX list found in index")
    raw = gzip.decompress(fetch(f"{RAW_BASE}/{files[-1]}")).decode("utf-8", "replace")
    lines = raw.strip().splitlines()
    col = lines[0].split(",").index("origin") if "," in lines[0] else 0
    domains: list[str] = []
    for line in lines[1:]:
        host = normalize_origin(line.split(",")[col] if "," in line else line)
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


def dedupe_domains(domains: list[str], ownership: list[tuple[str, str]]) -> list[str]:
    seen: set[str] = set()
    kept: list[str] = []
    for d in domains:
        org = org_for(d, ownership)
        if org:
            if org in seen:
                continue
            seen.add(org)
        kept.append(d)
    return kept
