# PQ Root Watch — design

**Date:** 2026-12-03
**Status:** draft for review
**Working title:** *Are we PQ yet?* (name still open — see Open items)

## Intent and why

A public-service one-page dashboard tracking the **post-quantum migration of TLS root
certificates and root-of-trust verification** — the authentication half of the PQC
transition. Rationale: a root certificate is the highest-value target in the chain.
A cryptographically-relevant quantum computer (CRQC) that forges one root signature
doesn't break one site; it silently breaks every chain anchored under it. Key exchange
(the "easy half", ML-KEM hybrids) is largely deployed industry-wide; the trust-anchor
half is barely started and its path was unsettled in 2026 (Chrome's Merkle Tree bet vs.
ML-DSA X.509 vs. composite). Nobody publishes an org-by-org scorecard of who has
announced what, what browsers will verify, and where the deadlines sit. This page is
that scorecard.

**Audiences, in priority order:**

1. **Journalists** — hard facts with provenance: a headline number, every claim dated
   and cited.
2. **Engineers** — which algorithms to migrate their own organization to, and what the
   browsers/engines actually support today.
3. **Policy people** — dated timeline of announcements and root-program decisions,
   showing how timelines shift as information arrives.

## Goals (revised 2026-12-03 after data spike — see "Spike findings")

**Governing principle (partner, 2026-12-03): actions speak louder than
announcements.** The public reads measured deployment, not claims. Page 1 is
facts only (headline, bar, table); all narrative explanation lives on the
methodology page; announcements are context, explicitly framed as words rather
than actions.

**Page 1 — the audit (the PSA):**
- Headline: **"0 / 100 top sites rest on a post-quantum trust anchor"** as a bar to
  100% (areweacpyet-style), with a one-paragraph statement explaining how the audit
  works and why the number is pinned (Chrome: "no immediate plan" for PQ X.509 roots;
  its path is Merkle Tree Certificates, CQRS requirements targeted Q3 2027).
- Per-site table below the bar: site, root CA, org, signature algorithm, PQ status
  (✗ classical today), link to the leaf cert's CT log entry (crt.sh). Same-org
  sites deduplicated via a curated ownership map for diversity (140 → ~125).
- The concentration finding is a first-class stat: 132 top sites anchored to 13
  distinct roots; top 4 roots cover 77% (spike, 2026-12-03).

**Page 2 — announcements/timeline (the shifting picture):**
- Weekly automated candidate scan via `bx` (Brave Search) + hand-curated entries:
  org announcements (Amazon, Anthropic, Apple, Cloudflare, Google, Microsoft,
  OpenAI, Oracle + major CAs), root-program policy changes, dated, cited,
  "changed" badges. Manual updates by the maintainer; every entry stamped with
  last-human-review date.

## Non-goals (v1)

- Traffic-level key-exchange stats (link to Cloudflare Radar instead; don't duplicate).
- Engine library verification audit (BoringSSL/NSS/WebKit sources) — future
  refinement; v1 tracks trust anchors and announcements only.
- Standalone CT-log-wide PQ-OID scan — replaced by per-site CT links from the audit.
- Quantum hardware news; non-TLS surfaces (VPN, SSH, code signing, firmware).
- Scoring private/internal PKIs; a live service or per-site drill-down UI.

## Anti-goals (failure modes)

- Fear-mongering without dates or sources; also false reassurance by mixing the
  key-exchange half (green) into the authentication story.
- Silent staleness: any number on the page without a visible "as of" date.
- Unsound claims: nothing on the page without a citation link or an audit-artifact
  path a reader can check.

## Constraints

- **No server.** GitHub Pages only. Static HTML/CSS; reading the page must not
  require JavaScript (a tiny progressive-enhancement script is acceptable).
- **Daily refresh** via GitHub Actions (partner upgraded the weekly proposal to daily).
- Audit scripts **fail soft**: if an audit errors, the page still renders with
  last-good data plus a visible "audit failed on <date>" badge. A red dashboard must
  never be a broken dashboard.
- Every automated cell carries: value, audit timestamp, evidence link. Every curated
  cell carries: citation URL, last-human-review date.
- Cost: $0 (Actions minutes for public repos are free; Tranco and crt.sh are free
  with polite rate limits).

## Approaches considered

**Build shape**

- **A. Hand-curated static page** — simplest, most authoritative voice, but goes stale
  silently; fatal for the policy audience.
- **B. Static page + scheduled audits** *(picked)* — automation computes the countable
  facts daily; humans curate announcements and policy entries; every cell visibly
  dated. Freshness is provable, cost is zero.
- **C. Live dashboard service** — continuous CT streaming, per-site drill-down.
  Rejected: turns a PSA into an ops burden and duplicates Cloudflare Radar.

**Headline metric**

- **1. Headline the zero and explain why it can't move** *(picked, combined with 3)*
- 2. Reframe as "chains a quantum attacker could forge" (100/100 falling) — same data,
  different framing; kept as a presentation toggle for the builder, not a separate
  dataset.
- 3. Track the pipeline (root programs × org commitments × engine support) — picked as
  the body of the page; it's the number that actually moves in the next 2–3 years.

**Look**

- Statement layer from nophonehome.com (manifesto up top, calm PSA voice).
- Dashboard layer from areweacpyet.com (big numbers, green/red cards, legend line,
  prominent "Last updated" footer).

## The decided parts

**Page structure (top to bottom)**

1. Headline block: `0 / 100` big number + one-line explanation + as-of stamp.
2. Statement block: **one short paragraph maximum** — why roots are the high-value
   target, the Chrome quote with its date, why the headline is pinned at zero.
   Everything else (three competing paths, MTC/CQRS phases, audit mechanics)
   belongs on the methodology page, not the front page.
3. Dashboard blocks (areweacpyet cards/tables): org scorecard, engine verification,
   root-program policies.
4. Timeline: reverse-chronological, dated, sourced, "changed" badges.
5. Engineer guidance block.
6. Methodology page (linked): how each number is computed, audit definitions, failure
   behavior. A journalist's "how do you know?" lands here.
7. Footer: last-updated stamp, data license, repo link, contact.

**Data flow**

- Repo layout: JSON data files (machine-written by audits) + curated YAML/MD (human
  entries) + a small build step that renders static HTML. Generator choice is the
  builder's (prefer plain templating over a framework; no heavy SSG needed).
- `update.yml` workflow: daily cron → runs the three audits → writes JSON + audit
  metadata → rebuilds page → commits + deploys. Run failures leave last-good data and
  set the "audit failed" badge.

**Audit definitions**

1. **Engine verification audit** — shallow/sparse clone of each engine repo; search
   for FIPS 204 ML-DSA verification, FIPS 205 SLH-DSA, Merkle Tree certificate
   support (draft-davidben-tls-merkle-tree-certs), composite signature OIDs. Record
  : supported? / since which release / evidence file@commit URL. Candidate repos:
   BoringSSL, NSS, WebKit, OpenSSL, rustls (Go crypto/tls optional secondary).
2. **CT log audit** — search public CT data for certificates carrying PQ signature or
   key OIDs (ML-DSA 2.16.840.1.101.3.4.3.17–19, SLH-DSA .20–21, composite
   equivalents); classify hits: public-trust vs. test/private. Expected result is
   near zero under Chrome policy — the count itself is the finding. Source: crt.sh
   by default (rate-limit politely); builder may swap to cert-spotter or direct log
   APIs if crt.sh can't express the query.
3. **Top-100 anchor audit** — fetch Tranco top 100 → capture each site's chain
   (`openssl s_client`) → match the anchor against CCADB / Chrome / Mozilla / Apple /
   Microsoft root lists → classify: classical vs. PQ-signed vs. Merkle-Tree-anchored
   → produce the headline count and a per-root concentration stat ("87 of the top 100
   anchor to just 5 roots") as a journalist-friendly secondary fact.

**Curated content** (hand-maintained, cited): org scorecard announcements, root-program
policy entries, timeline entries, engineer guidance text.

**Primary sources (verified 2026-12-03)**

- Chrome position, exact wording: "Chrome has no immediate plan to add traditional
  X.509 certificates containing post-quantum cryptography to the Chrome Root Store."
  — Chrome Secure Web Networking Team, 2026-02-27,
  https://blog.google/security/cultivating-a-robust-and-efficient-quantum-safe-https/
- Chromium four-stage PQ authentication roadmap (PQ options → opt-in HRPQ →
  PQ-CA-only downgrade protection → far-future PQ-only), David Benjamin & Joe
  DeBlasio, 2026-02-27,
  https://www.chromium.org/Home/chromium-security/post-quantum-auth-roadmap/
- Chrome Quantum-resistant Root Program testing instructions (last updated
  2026-10-28), https://googlechrome.github.io/chromerootprogram/cqrp/testing/

**Headline semantics (decided — veto-able)**

- A site counts as "quantum-safe" only if the trust path a PQ-capable browser
  verifies *by default* anchors to a post-quantum trust anchor (MTC tree head key or
  PQ-signed root). A classical cross-sign alongside a PQ anchor does not count — a
  CRQC forges the classical anchor, so the chain falls unless the classical path is
  invisible to PQ-capable clients.
- Denominator = sites whose chain was successfully captured. Uncapturable sites are
  excluded and shown ("N / 97 · 3 untestable"), never silently counted as zero.
- These semantics are the number journalists will quote; they are restated verbatim
  on the methodology page.

**Evidence bar for "announced PQ plans" (decided — veto-able)**

- A row may claim "announced" only with a primary, public, dated source authored or
  published by the org itself: official blog post, official documentation, official
  standards-body position statement.
- Each announcement cell carries a claim-strength label: `official blog` >
  `official docs` > `conference talk` > `credible press`. Press-only claims display
  but cannot flip a row to a checkmark.

**Spike findings (2026-12-03, /tmp/pq_spike_results.json)**

- CrUX latest global list, top 140 origins: 132 TLS captures succeeded, 8 failed
  (timeouts / no TLS) — real-world failure rate confirms the "untestable" rule.
- 132/132 roots identified against the Mozilla bundle (curl.se cacert.pem): 13
  distinct roots; GTS Root R4 ×45, ISRG X2 ×25, DigiCert G2 ×19, Amazon Root CA 1
  ×12, ISRG X1 ×9, DigiCert G3 ×7, Sectigo R46 ×5, USERTrust RSA ×4, others ×15.
- Signature algorithms: ECDSA-SHA384 ×78, RSA-SHA256 ×44, RSA-SHA384 ×10. PQ: 0.
- crt.sh per-cert links verified live (HTML 200; JSON API flaky — page links out
  only, the audit pipeline never calls crt.sh at runtime).
- Org dedup via a curated ownership map (regex seed in spike → curated YAML in v1).

**Maintenance model (decided)**: daily audit runs unattended; page 2 gets a weekly
automated `bx` candidate scan plus manual curation by the maintainer. All curated
cells carry last-human-review dates; automated staleness badges flag anything older
than 30 days. Owner: the human partner, with agent assistance.

## Left to the builder

- Static generator + templating choice; minimal-JS behavior.
- JSON schema for audit outputs and the `as-of`/evidence metadata shape.
- Concretely: crt.sh query strategy, Tranco fetch, root-list matching (SKi/AIA
  matching vs. name matching — pick and document in methodology), sparse-clone
  strategy per engine, symbol/pattern lists for audit 1 (with a test fixture per
  engine so a false "✓" is catchable).
- Card/table HTML+CSS realizing the areweacpyet card feel; accessible color choices.
- Workflow caching and rate-limit backoff.

## Open items

1. ~~Maintenance model~~ — **decided**: weekly manual curation + weekly `bx` scan;
   staleness badges after 30 days.
2. Site name and repo slug — **decided for v1 (my call, refine later)**: repo
   `pq-root-watch`, page title "PQ Root Watch" with the question-style tagline "Are
   the web's trust anchors quantum-safe yet?". Domain/name revisit before launch.
3. Repo location — **local for now** (`~/Work/pq-root-watch`); GitHub + Pages at
   first push.
4. ~~Add major CAs tier~~ — **decided**: page 2 announcements include DigiCert,
   Entrust, Sectigo, Let's Encrypt/ISRG alongside the named orgs.
5. Data + code license — **decided (my call)**: CC-BY-4.0 for data/audit output,
   MIT for code.
6. Contact identity shown on the page — placeholder until launch.
