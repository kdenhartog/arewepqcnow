# PQ Root Watch Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A static two-page PSA site tracking post-quantum readiness of TLS trust anchors: page 1 audits the top-100 sites' root certificates daily (headline bar 0/100 → 100%, per-site table with CT links), page 2 tracks dated announcements weekly.

**Architecture:** Pure-Python stdlib audit pipeline (`audit/`) writes `data/latest.json`; a stdlib-only builder (`build.py`) renders static HTML from JSON data + curated JSON into `_site/`. No framework, no client JS required. GitHub Action runs the daily audit; the weekly `bx` announcement scan runs locally only (its API key lives behind the Proton Pass gate, which does not exist in CI).

**Tech Stack:** Python 3.10+ stdlib, `openssl s_client`/`openssl x509` subprocesses, pytest (dev-only), GitHub Actions + Pages.

**Spec:** `docs/superpowers/specs/2026-12-03-pq-root-watch-design.md` (read it first; it pins headline semantics, evidence bar, primary sources, and the spike baseline: 132/140 captured, 13 distinct roots, 0 PQ).

## Global Constraints

- Python 3 stdlib only for `audit/` and `build.py`; pytest is the sole dev dependency. No npm, no SSG framework.
- Every rendered number carries an as-of timestamp; every curated cell carries `last_reviewed`; staleness badge after 30 days (spec: anti-goals).
- Fail-soft: a run that captures fewer than `MIN_SUCCESSFUL = 50` chains must exit non-zero and NOT overwrite `data/latest.json` (page keeps last-good data; workflow keeps old artifact).
- External endpoints pinned: CrUX list index `https://api.github.com/repos/zakird/crux-top-lists/contents/data/global` (pick last `*.csv.gz`, fetch from `https://raw.githubusercontent.com/zakird/crux-top-lists/main/data/global/<file>`); Mozilla bundle `https://curl.se/ca/cacert.pem`; CT link `https://crt.sh/?q={leaf_sha256_hex_lowercase_nocolons}`.
- PQ signature families = ML-DSA (OIDs `2.16.840.1.101.3.4.3.17`, `.18`, `.19`) and SLH-DSA (`.20`, `.21`), matched on OID or name substring (`mldsa`, `ml-dsa`, `dilithium`, `slh-dsa`, `sphincs`), case-insensitive.
- Headline format: `"{pq_anchored} / {tested}"`; bar width = `pq_anchored / tested * 100`.
- Unknown anchor (issuer DN not in bundle) → row shows the raw issuer DN with badge "unverified anchor"; excluded from root-concentration stats, counted in tested.
- The `bx` scan script never runs in CI and never handles the API key (wrapper resolves it via pass-cli; see `~/.agents/tools.md`).
- License files: `LICENSE-CODE` (MIT), `LICENSE-DATA` (CC-BY-4.0).

## Review Focus

- CrUX origins can carry paths, ports, or non-443 schemes (`https://x:8443/p`) — normalization must yield a bare hostname or skip the row, never crash (test in Task 4).
- IDN domains arrive Unicode-encoded; `openssl s_client -servername` needs IDNA ASCII (`food.gov.uk` vs `xn--…`) — convert with `encodings.idna` before capture (test in Task 4).
- Servers that truncate the chain or send no root: audit must record the raw issuer DN and move on, never attribute a guessed root (test in Task 6).
- A total-outage audit run (0 captured) must preserve the previous `latest.json` byte-for-byte (test in Task 6).
- Announcement entries missing `last_reviewed` must render with the stale badge, not silently pass (test in Task 9).

---

### Task 1: Repo scaffold with working pytest

**Files:**
- Create: `audit/__init__.py` (empty), `tests/__init__.py` (empty), `tests/test_scaffold.py`, `.gitignore`, `LICENSE-CODE`, `LICENSE-DATA`, `README.md` (5 lines: what the repo is, spec + plan pointers)

**Interfaces:**
- Produces: runnable `pytest`; git repo initialized.

- [ ] **Step 1: Write the placeholder test** `tests/test_scaffold.py`

```python
def test_pytest_runs():
    assert True
```

- [ ] **Step 2: Run** `pytest -q` — expected: 1 passed (create the venv-free install if pytest missing: `pip install pytest`)
- [ ] **Step 3:** Create the empty files, `.gitignore` (`_site/`, `__pycache__/`, `*.pyc`, `data/cache/`), both LICENSE files (MIT text; CC-BY-4.0 full text), README stub.
- [ ] **Step 4:** `git init && git add -A && git commit -m "chore: scaffold pq-root-watch"`

### Task 2: PQ signature classification (`audit/classify.py`)

**Files:**
- Create: `audit/classify.py`
- Test: `tests/test_classify.py`

**Interfaces:**
- Produces: `is_pq_signature(sigalg: str) -> bool`, `sig_family(sigalg: str) -> str` returning one of `"ML-DSA" | "SLH-DSA" | "RSA" | "ECDSA" | "unknown"`.

- [ ] **Step 1: Write the failing tests**

```python
from audit.classify import is_pq_signature, sig_family

def test_pq_by_name_and_oid():
    assert is_pq_signature("ML-DSA-65") and is_pq_signature("mldsa44")
    assert is_pq_signature("2.16.840.1.101.3.4.3.17") and is_pq_signature("SLH-DSA-SHA2-128s")
    assert is_pq_signature("id-ml-dsa-65 (2.16.840.1.101.3.4.3.18)")

def test_classical_and_unknown():
    assert not is_pq_signature("ecdsa-with-SHA384") and not is_pq_signature("sha256WithRSAEncryption")
    assert sig_family("ecdsa-with-SHA384") == "ECDSA"
    assert sig_family("sha384WithRSAEncryption") == "RSA"
    assert sig_family("ML-DSA-87") == "ML-DSA" and sig_family("SLH-DSA-SHAKE-256s") == "SLH-DSA"
    assert sig_family("weird-thing") == "unknown"
```

- [ ] **Step 2:** `pytest tests/test_classify.py -q` — expected: FAIL (module missing)
- [ ] **Step 3:** Implement both functions; family matched on lowercase substring checks in order: `mldsa|ml-dsa|dilithium|2.16.840.1.101.3.4.3.1[789]` → ML-DSA; `slh|sphincs|2.16.840.1.101.3.4.3.2[01]` → SLH-DSA; `rsa` → RSA; `ecdsa|ecdsa-with` → ECDSA; else unknown.
- [ ] **Step 4:** `pytest tests/test_classify.py -q` — expected: PASS
- [ ] **Step 5:** `git add -A && git commit -m "feat: PQ signature classification"`

### Task 3: Root store parsing and DN lookup (`audit/roots.py`)

**Files:**
- Create: `audit/roots.py`
- Test: `tests/test_roots.py`, fixture `tests/fixtures/roots-sample.pem` (copy 3 certs out of `curl.se/ca/cacert.pem` at execution time — must include one with `O = ` org and one ECDSA root)

**Interfaces:**
- Consumes: nothing yet.
- Produces: `normalize_dn(dn: str) -> str` (split on `,`, trim, lowercase, sort parts); `parse_bundle(pem_text: str) -> dict[str, dict]` keyed by `normalize_dn(subject)` with values `{"cn": str, "org": str, "sigalg": str, "not_after": str}` (fields from `openssl x509 -noout -subject -enddate -text`, org = first `O=` component, sigalg = first `Signature Algorithm:` line); `find_root(dn_candidates: list[str], bundle: dict) -> dict | None` (first candidate whose `normalize_dn` hits the bundle).

- [ ] **Step 1: Write the failing tests** — normalize: `"CN = Foo, O = Bar Inc, C = US"` normalizes equal to `"c=us,o=bar inc,cn = foo"` (assert `normalize_dn(a) == normalize_dn(b)`); parse: bundle has 3 entries, entry lookup by the fixture's subject DN returns non-empty `cn`/`org`, correct `sigalg` family via Task 2's `sig_family`; find_root: `find_root([subject_dn_of_cert_2], bundle)` returns that entry, `find_root(["CN=Nope"], bundle) is None`.
- [ ] **Step 2:** `pytest tests/test_roots.py -q` — expected: FAIL
- [ ] **Step 3:** Implement; shell out to `openssl x509` per cert block (subprocess, same as spike).
- [ ] **Step 4:** `pytest tests/test_roots.py -q` — expected: PASS
- [ ] **Step 5:** Commit: `"feat: root bundle parsing and DN lookup"`

### Task 4: Domain list, IDNA, ownership dedup (`audit/domains.py`)

**Files:**
- Create: `audit/domains.py`, `data/ownership.json` (seed from the spike regex map: entries `{"match": "<regex>", "org": "Google"}` … include Google, Amazon, Microsoft, Apple, Meta, ByteDance, Netflix, Wikimedia, Reddit, OpenAI, Anthropic, Oracle, Yandex, Tencent, Alibaba, Baidu, VK, Telegram, Pinterest, Snap, Disney, BBC, NYT, Zoom, Adobe, PayPal, Salesforce, IBM, Discord, Spotify, Roblox, Naver, Huawei, Samsung, DuckDuckGo, Canva, "(adult)")
- Test: `tests/test_domains.py`, fixture `tests/fixtures/crux-sample.csv.gz` (gzip 6 lines: header `origin,rank` + rows incl. `https://www.google.com/`, `https://youtube.com/`, `https://food.gov.uk:8443/path`, `https://münchen.de/`, `https://bad`, `https://www.amazon.de/`)

**Interfaces:**
- Produces: `normalize_origin(origin: str) -> str | None` (strip scheme, cut at `/`, strip port, IDNA-encode via `encodings.idna.ToASCII` per label joined with dots, lowercase; return `None` when no dot remains); `fetch_crux_domains(limit: int, index_url: str = INDEX_URL, fetch=http_get) -> list[str]` (find last `*.csv.gz` in the index JSON, download, gunzip, take `origin` column, normalize, first `limit` kept in order); `dedupe_domains(domains: list[str], ownership: list[tuple[str, str]]) -> list[str]` (first site of each org kept; `org_for(domain, ownership)` = first regex `re.search` hit).

- [ ] **Step 1: Write the failing tests** — `normalize_origin("https://food.gov.uk:8443/path") == "food.gov.uk"`; `normalize_origin("https://bad") is None`; `normalize_origin("https://münchen.de/") == "xn--mnchen-3ya.de"`; `fetch_crux_domains(3, fetch=lambda url: fixture_bytes if "raw.githubusercontent" in url else index_json)` returns 3 hostnames in order; `dedupe_domains(["www.google.com","youtube.com","www.amazon.de"], [("goog|youtube","Google"),("amazon","Amazon")]) == ["www.google.com","www.amazon.de"]`.
- [ ] **Step 2:** `pytest tests/test_domains.py -q` — expected: FAIL
- [ ] **Step 3:** Implement; `fetch` is a module-level `http_get(url) -> bytes` using `urllib.request` with the UA header `pq-root-watch/0.1`, injectable for tests.
- [ ] **Step 4:** `pytest tests/test_domains.py -q` — expected: PASS
- [ ] **Step 5:** Commit: `"feat: crux domain list, idna, ownership dedupe"`

### Task 5: Chain capture and parsing (`audit/capture.py`)

**Files:**
- Create: `audit/capture.py`
- Test: `tests/test_capture.py`, fixture `tests/fixtures/s_client_output.txt` (record once at execution time: `echo | openssl s_client -connect example.com:443 -servername example.com -showcerts > tests/fixtures/s_client_output.txt`)

**Interfaces:**
- Produces: `parse_chain(raw: str) -> dict | None` with keys `{"chain_len": int, "leaf_sha256": str|None, "leaf_issuer_dn": str|None, "last_subject_dn": str|None, "last_issuer_dn": str|None}` (leaf = first PEM block, last = final PEM block; sha256 = `openssl x509 -noout -fingerprint -sha256`, hex lowercase no colons; `None` when zero PEM blocks); `capture_chain(host: str, timeout: float = 12.0) -> dict` returning `{"host": host, "status": "ok"|"no-tls"|"error", **parse_chain(...) or {}}` (subprocess `openssl s_client -connect host:443 -servername host -showcerts`, stdin closed).

- [ ] **Step 1: Write the failing tests** — `parse_chain(fixture_text)` returns `chain_len >= 2`, `leaf_sha256` is 64 lowercase hex chars; `parse_chain("")` returns `None`; leaf sha256 format: assert no `:` and no uppercase in result.
- [ ] **Step 2:** `pytest tests/test_capture.py -q` — expected: FAIL
- [ ] **Step 3:** Implement (spike logic, factored; no dedup of certs, count all PEM blocks).
- [ ] **Step 4:** `pytest tests/test_capture.py -q` — expected: PASS
- [ ] **Step 5:** Commit: `"feat: chain capture and parse"`

### Task 6: Audit orchestration with fail-soft (`audit/run.py`)

**Files:**
- Create: `audit/run.py`
- Test: `tests/test_run.py`

**Interfaces:**
- Consumes: Tasks 2–5 signatures.
- Produces: `run_audit(domains: list[str], ownership: list, bundle: dict, capture_fn=capture_chain) -> dict` producing the `latest.json` document: `{"as_of": iso8601, "source": {"name": "CrUX top domains", "url": INDEX_URL}, "summary": {"tested": int, "pq_anchored": int, "untestable": [hosts], "unverified_anchors": [hosts], "distinct_roots": int, "top_roots": [{"cn","org","sigalg","sites"}...]}, "sites": [{"domain","org","root_cn","root_org","root_sigalg","pq": bool,"ct_url"}...]}`; `write_latest(result: dict, path: str) -> bool` returning False and leaving the file untouched when `result["summary"]["tested"] < MIN_SUCCESSFUL (50)`, else writing and returning True.

- [ ] **Step 1: Write the failing tests** — using a fake `capture_fn` returning canned dicts for 3 hosts (one ok+known root, one ok+unknown issuer DN, one error): `run_audit` summary has `tested == 2`, `pq_anchored == 0`, unknown-DN host listed in `unverified_anchors` AND still counted in `tested`, errored host in `untestable`; `sites` rows carry `ct_url == "https://crt.sh/?q=" + leaf_sha256`; `write_latest` with `tested=2 < 50` → returns False and file content unchanged (write sentinel first); with `MIN_SUCCESSFUL` monkeypatched to 2 → file rewritten and starts with `as_of`.
- [ ] **Step 2:** `pytest tests/test_run.py -q` — expected: FAIL
- [ ] **Step 3:** Implement; CLI entry `python3 -m audit.run --limit 140 --out data/latest.json --bundle-cache data/cache/cacert.pem` that exits 1 when `write_latest` returns False.
- [ ] **Step 4:** `pytest tests/test_run.py -q` — expected: PASS
- [ ] **Step 5:** Commit: `"feat: audit orchestration with fail-soft persistence"`

### Task 7: Static builder and page 1 (`build.py`, `site/`)

**Files:**
- Create: `build.py`, `site/templates.py`, `site/style.css`
- Test: `tests/test_build.py`

**Interfaces:**
- Consumes: `latest.json` shape from Task 6.
- Produces: `render_index(latest: dict) -> str` (full HTML doc); CLI `python3 build.py --site-dir _site` reading `data/latest.json` + `data/announcements.json`, writing `_site/index.html`, `_site/timeline.html`, `_site/methodology.html`, `_site/style.css`. Templates are Python f-string functions in `site/templates.py` (`base(title, body, updated) -> str`, `index_page(latest) -> str`, `timeline_page(entries, now) -> str`, `methodology_page() -> str`); `style.css` hand-written, dark-on-light, green/red accents, no JS.

- [ ] **Step 1: Write the failing tests** — given the Task 6 fixture result: `render_index` output contains the exact headline `0 / 2`, a `bar` element with `width: 0%`, the string `unverified anchor` for the unknown-DN host, `https://crt.sh/?q=` link, `as of` timestamp, the Chrome quote `no immediate plan`, and the concentration line mentioning `13` roots when `distinct_roots == 13` (assert on the fixture's own value interpolated).
- [ ] **Step 2:** `pytest tests/test_build.py -q` — expected: FAIL
- [ ] **Step 3:** Implement page 1 per spec page structure: headline block → statement (spec "Primary sources" quotes) → bar → concentration stat → per-site table (site, org, root CN, root org, algorithm, PQ ✗/✓, CT link) → footer with last-updated + licenses + repo link.
- [ ] **Step 4:** `pytest tests/test_build.py -q` — expected: PASS
- [ ] **Step 5:** Commit: `"feat: page 1 builder — bar, statement, per-site table"`

### Task 8: Live smoke run (spike parity)

**Files:** none created (verification task).

- [ ] **Step 1:** `python3 -m audit.run --limit 140 --out data/latest.json` (real network). Expected: exit 0; `summary.pq_anchored == 0`; `tested >= 120`; `distinct_roots <= 20`.
- [ ] **Step 2:** `python3 build.py --site-dir _site && python3 -m http.server --directory _site 8137 &` then open `http://localhost:8137/` in a browser tab and confirm: bar at 0%, table populated, CT links open crt.sh. Kill the server.
- [ ] **Step 3:** `git add data/latest.json && git commit -m "data: first full audit"`

### Task 9: Announcements page with staleness (`data/announcements.json`, timeline)

**Files:**
- Create: `data/announcements.json` (seed with the 3 spec primary sources as entries: Google blog 2026-02-27, Chromium roadmap 2026-02-27, CQRP testing 2026-10-28; fields `{"date","org","title","url","claim_strength","summary","changed": false,"last_reviewed": "2026-12-03"}`)
- Modify: `site/templates.py` (`timeline_page`), `build.py`
- Test: `tests/test_timeline.py`

**Interfaces:**
- Produces: `stale(last_reviewed: str, now: date) -> bool` (True when older than 30 days or missing/invalid).

- [ ] **Step 1: Write the failing tests** — entry with `last_reviewed = "2026-01-01"` renders the `stale` badge; entry without `last_reviewed` renders the `stale` badge; `changed: true` renders the `changed` badge; entries sort by `date` descending; page contains each seeded source URL.
- [ ] **Step 2:** `pytest tests/test_timeline.py -q` — expected: FAIL
- [ ] **Step 3:** Implement `timeline_page` + `stale` (reverse-chron list, dated entries, badges).
- [ ] **Step 4:** `pytest tests/test_timeline.py -q` — expected: PASS
- [ ] **Step 5:** Commit: `"feat: announcements timeline with staleness badges"`

### Task 10: Weekly bx scan script (`scripts/announce-scan.sh`)

**Files:**
- Create: `scripts/announce-scan.sh` (local-only; never in CI)

- [ ] **Step 1:** Implement: for each org in the spec list (the 8 named + DigiCert, Entrust, Sectigo, ISRG/Let's Encrypt), run `bx search --count 5 --freshness=py "post-quantum root certificate <org>"` (check `bx --help` for exact flags first) and append `## <org>` + result titles/URLs to `data/scan-candidates-<date>.md`; exit 0 even when bx errors (print warning).
- [ ] **Step 2:** Run it once locally: expected: candidate file created with results for at least 3 orgs (bx is configured on this machine; its key never appears in output). Add the file pattern to `.gitignore` except a committed `data/scan-candidates-latest.md`? No — candidates are working files; gitignore `data/scan-candidates-*`.
- [ ] **Step 3:** Commit: `"feat: weekly bx announcement scan script"`

### Task 11: Methodology page (`site/templates.py`, `build.py`)

**Files:**
- Modify: `site/templates.py` (`methodology_page`), `build.py`
- Test: `tests/test_methodology.py`

- [ ] **Step 1: Write the failing test** — rendered methodology contains, verbatim: the Chrome quote sentence from the spec's "Primary sources", all three source URLs, the headline-semantics bullets (default-path rule, untestable rule), the sources of the domain list and root bundle with their URLs, and the failure badge explanation.
- [ ] **Step 2:** `pytest tests/test_methodology.py -q` — expected: FAIL
- [ ] **Step 3:** Implement from the spec's "Headline semantics", "Audit definitions" (top-100 audit), "Primary sources" sections.
- [ ] **Step 4:** `pytest tests/test_methodology.py -q` — expected: PASS
- [ ] **Step 5:** Commit: `"feat: methodology page"`

### Task 12: Daily GitHub Action (`update.yml`)

**Files:**
- Create: `.github/workflows/update.yml`

- [ ] **Step 1:** Implement: `on: schedule: cron "17 3 * * *"` + `workflow_dispatch`; steps: checkout → `setup-python` 3.12 → `pip install pytest` → run `pytest -q` → `python3 -m audit.run --limit 140 --out data/latest.json` → `python3 build.py --site-dir _site` → commit `data/` if changed (git-auto-commit style inline: `git add data/ && git diff --cached --quiet || git commit`) → deploy `_site/` via `actions/upload-pages-artifact` + `actions/deploy-pages` (Pages from workflow, not branch).
- [ ] **Step 2:** Validate: `python3 -c "import sys, re; t = open('.github/workflows/update.yml').read(); assert 'cron' in t and 'audit.run' in t and 'deploy-pages' in t"`; note in the file's header comment that pytest/audit failures must not deploy (use `if: success()` gating on the deploy steps).
- [ ] **Step 3:** Commit: `"ci: daily audit + pages deploy"`

### Task 13: Whole-suite verification + visual proof

- [ ] **Step 1:** `pytest -q` — all tests pass.
- [ ] **Step 2:** Fresh full run: `rm -rf data/latest.json _site && python3 -m audit.run --limit 140 --out data/latest.json && python3 build.py --site-dir _site` — exit 0.
- [ ] **Step 3:** Serve `_site/` and open both pages in a browser; confirm headline, table, timeline badges, methodology links all render (visual proof, per spec "Definition of done": a fresh reader understands the zero in 30 seconds).
- [ ] **Step 4:** Final commit if anything drifted: `"chore: final polish"`.
