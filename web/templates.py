"""HTML templates for PQ Root Watch. Stdlib f-strings only, no client JS required."""

import html as _html

from audit.classify import is_pq_signature, sig_family

CHROME_QUOTE = ("Chrome has no immediate plan to add traditional X.509 certificates "
                "containing post-quantum cryptography to the Chrome Root Store.")

SITE = "Are We Using Post Quantum Crypto Now?"

_PAGE_DESCRIPTIONS = {
    "home": ("Daily audit of the top 50 sites: post-quantum TLS handshakes are "
             "here, but are root certificates quantum-safe yet?"),
    "timeline": ("Dated announcements on the road to post-quantum root "
                 "certificates, each with a primary source."),
    "methodology": "How the PQ Root Watch audit works, and where every claim comes from.",
}

# Small inline SVG glyphs per signature family so rows scan without reading.
_ALG_GLYPHS = {
    "RSA": '<svg class="agi" viewBox="0 0 14 14" aria-hidden="true"><circle cx="4.2" cy="7" r="2.6"/><rect x="6.4" y="6.2" width="6.6" height="1.7" rx="0.8"/><rect x="10.4" y="8" width="1.7" height="1.7"/></svg>',
    "ECDSA": '<svg class="agi" viewBox="0 0 14 14" aria-hidden="true"><path d="M1 11 C4 3, 9 3, 13 6" fill="none" stroke-width="1.8"/><circle cx="4" cy="6.4" r="1.5"/><circle cx="10" cy="5" r="1.5"/></svg>',
    "ML-DSA": '<svg class="agi" viewBox="0 0 14 14" aria-hidden="true"><rect x="1.5" y="1.5" width="3.4" height="3.4" rx="0.7"/><rect x="5.3" y="5.3" width="3.4" height="3.4" rx="0.7"/><rect x="9.1" y="1.5" width="3.4" height="3.4" rx="0.7"/><rect x="1.5" y="9.1" width="3.4" height="3.4" rx="0.7"/><rect x="9.1" y="9.1" width="3.4" height="3.4" rx="0.7"/></svg>',
    "SLH-DSA": '<svg class="agi" viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="2.2" r="1.6"/><circle cx="3.6" cy="7" r="1.6"/><circle cx="10.4" cy="7" r="1.6"/><circle cx="1.6" cy="11.6" r="1.6"/><circle cx="5.6" cy="11.6" r="1.6"/><circle cx="9.4" cy="11.6" r="1.6"/><circle cx="12.4" cy="11.6" r="1.2"/></svg>',
    "unknown": '<svg class="agi" viewBox="0 0 14 14" aria-hidden="true"><circle cx="7" cy="7" r="5" fill="none" stroke-width="1.8"/><circle cx="7" cy="7" r="1.4"/></svg>',
}


def _alg_pill(sigalg: str) -> str:
    family = sig_family(sigalg)
    slug = family.lower().replace("-", "")
    icon = _ALG_GLYPHS.get(family, _ALG_GLYPHS["unknown"])
    label = family if family != "unknown" else "other"
    title = _html.escape(sigalg, quote=True)
    return (f'<span class="alg alg-{slug}" title="signature algorithm: {title}">'
            f'{icon}<span>{_html.escape(label)}</span></span>')


def _statement(latest: dict) -> str:
    s = latest["summary"]
    classical = s["tested"] - s["pq_anchored"]
    anchor_line = (f'all {s["tested"]} audited sites still trust a classical root'
                   if not s["pq_anchored"] else
                   f'{classical} of {s["tested"]} audited sites still trust a classical root')
    return f"""<p>Every website's security bottoms out in one of a small group of
root certificates, so watching those roots shows how the web is doing on its
move to post-quantum cryptography. Browsers already negotiate quantum-safe
TLS handshakes; what is still missing is the anchor: no root program accepts
post-quantum root certificates yet, so {anchor_line}
(<a href="methodology.html">why that pins the count at zero</a>, and the
<a href="timeline.html">timeline</a> tracks the path). The audit runs daily,
so you can watch that change happen.</p>"""


def base(title: str, body: str, updated: str, home: bool = False,
         description: str = "") -> str:
    home_link = "" if home else '<a href="index.html">Home</a>'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<link rel="icon" href="data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2032%2032'%3E%3Crect%20width='32'%20height='32'%20rx='7'%20fill='%2317202a'/%3E%3Ccircle%20cx='11'%20cy='12'%20r='5'%20fill='%23146c43'/%3E%3Ccircle%20cx='21'%20cy='21'%20r='5'%20fill='none'%20stroke='%23f6f5f1'%20stroke-width='2.5'/%3E%3C/svg%3E">
<link rel="stylesheet" href="style.css">
</head>
<body>
<main>
<header class="topnav">
{home_link}<a href="timeline.html">Timeline</a>
<a href="methodology.html">Methodology</a>
</header>
{body}
</main>
<footer>
<p>Last updated: <span class="nw">{updated}</span> &middot; Code:
<span class="nw">MIT</span> &middot; Data: <span class="nw">CC-BY-4.0</span> &middot;
<a href="methodology.html">Methodology</a> &middot;
<a href="timeline.html">Timeline</a></p>
</footer>
</body>
</html>"""


def _browsers_section(browsers: list) -> str:
    cards = []
    for b in browsers:
        kem = f'<span class="pill ok-pill">ML-KEM &#10003;</span>' if b.get("kem_ok") \
            else f'<span class="pill warn-pill">not yet</span>'
        certs_full = _html.escape(str(b.get("certs") or "unknown"), quote=True)
        pill_cls = "pilot-pill" if b.get("certs_state") == "pilot" else "warn-pill"
        certs = (f'<span class="pill {pill_cls} certpill" title="{certs_full}">'
                 f'{_html.escape(b.get("certs") or "unknown")}</span>')
        cite = (f'<a class="bcite" href="{_html.escape(b["citation_url"], quote=True)}">source '
                f'{_html.escape(str(b.get("citation_date") or ""))}</a>') if b.get("citation_url") else ""
        cite_row = f'<div class="brow">{cite}</div>' if cite else ""
        engine = _html.escape(b.get("engine") or "?")
        tls = _html.escape(b.get("tls") or "?")
        cards.append(f"""<div class="bcard">
<div class="bname">{_html.escape(b["browser"])}</div>
<div class="bstack" title="Engine: {engine} &middot; TLS library: {tls}">{engine} &middot; {tls}</div>
<div class="brow">{kem}</div>
<div class="brow">{certs}</div>
{cite_row}
</div>""")
    return f"""
<section class="card browsers">
<h2>Can your browser verify post-quantum?</h2>
<p class="note">Each card: engine and TLS library, then the ML-KEM handshake
status in stable releases and the root program's public position on
post-quantum roots today.</p>
<div class="browser-grid">
{''.join(cards)}
</div>
</section>"""


def index_page(latest: dict) -> str:
    s = latest["summary"]
    tested, pq = s["tested"], s["pq_anchored"]
    sites = latest.get("sites") or []
    pk = sum(1 for r in sites if r.get("pq_kem"))
    untestable = s.get("untestable", [])
    unverified = s.get("unverified_anchors") or []
    untested_note = (f' &middot; {len(untestable)} untestable' if untestable else "")
    unverified_note = (f' &middot; {len(unverified)} unverified' if unverified else "")
    top_roots = s["top_roots"]
    status_by_cn = {e["root_cn"]: e for e in latest.get("root_status") or []}
    any_pq = any(is_pq_signature(t["sigalg"]) for t in top_roots)
    pq_head = '<th>PQ-signed?</th>' if any_pq else ""

    # hero: the moving count in prose, one dot per site colored by its root
    zero_line = (" No browser root program accepts post-quantum roots yet, "
                 "so that count stays at zero until one ships its plan.") if not pq else ""
    answer = (f'<p class="answer"><strong>{pk} of {tested}</strong> sites completed '
              f'a post-quantum TLS handshake in this audit. '
              f'<strong>{pq} of {tested}</strong> anchor to a post-quantum root '
              f'certificate.{zero_line}</p>')

    palette = ["c1", "c2", "c3", "c4", "c5"]
    colors = {t["cn"]: palette[i] for i, t in enumerate(top_roots[:5])}
    rank = {t["cn"]: i for i, t in enumerate(top_roots)}
    n_top = sum(t["sites"] for t in top_roots[:5])
    n_rest = len(sites) - n_top
    ordered = sorted(sites, key=lambda r: (rank.get(r.get("root_cn") or "?", 99),
                                           r.get("domain") or ""))
    dots = []
    for r in ordered:
        cn = r.get("root_cn") or "?"
        name = cn if cn != "?" else (r.get("root_org") or "Unknown root")
        state = "post-quantum handshake" if r.get("pq_kem") else "classical handshake only"
        cls = "dot " + colors.get(cn, "cother") + (" pq" if r.get("pq_kem") else "")
        dots.append(f'<span class="{cls}" title="{_html.escape(str(r.get("domain") or ""), quote=True)}: '
                    f'{_html.escape(str(name), quote=True)} ({state})"></span>')
    if sites:
        legend = ('<div class="legend">'
                  '<span class="key"><span class="swatch on"></span>post-quantum handshake</span>'
                  '<span class="key"><span class="swatch"></span>classical handshake only</span>'
                  + "".join(f'<span class="key"><span class="swatch {colors[t["cn"]]}"></span>'
                            f'{_html.escape(t["cn"])} ({t["sites"]})</span>' for t in top_roots[:5])
                  + (f'<span class="key"><span class="swatch cother"></span>other roots ({n_rest})</span>'
                     if n_rest else "")
                  + '</div>')
        legend_parts = [f'{_html.escape(t["cn"])} serves {t["sites"]}' for t in top_roots[:5]]
        if n_rest:
            legend_parts.append(f'other roots serve {n_rest}')
        aria = (f'{pk} of {tested} sites completed a post-quantum TLS handshake. '
                f'One dot per site, colored by root certificate: ' + ", ".join(legend_parts) + ".")
        grid = (f'<div class="dotgrid" role="img" aria-label="{_html.escape(aria, quote=True)}">'
                + "".join(dots) + '</div>' + legend)
    else:
        grid = ""

    rows = []
    for t in top_roots:
        st = status_by_cn.get(t["cn"])
        root_name = t["cn"] if t["cn"] != "?" else (t["org"] if t["org"] != "?" else "Unknown root")
        cn_url = f"https://crt.sh/?q={_html.escape(root_name, quote=True)}"
        eta_full = _html.escape(str(st["eta"])) if st else ""
        if st and st.get("eta"):
            eta_year = _html.escape(str(st["eta"]).split(" (")[0])
            eta = (f'<span class="eta eta-yes" title="{eta_full}">{eta_year}</span>'
                   f'<a class="etalink" href="{_html.escape(st["citation_url"], quote=True)}" '
                   f'title="announcement {_html.escape(str(st.get("citation_date") or ""))}">source</a>') \
                if st.get("citation_url") else \
                f'<span class="eta eta-yes" title="{eta_full}">{eta_year}</span>'
        elif st:
            eta = (f'<span class="eta eta-unclear" title="no public commitment, reviewed '
                   f'{_html.escape(str(st.get("last_reviewed") or ""))}">Unclear</span>')
        else:
            eta = '<span class="eta eta-unclear" title="no public commitment found">Unclear</span>'
        pq_mark = ""
        if any_pq:
            pq_mark = ('<td data-label="PQ-signed?">' +
                       ('<span class="ok">✓</span>' if is_pq_signature(t["sigalg"])
                        else '<span class="bad">✗</span>') + '</td>')
        rows.append(f"""<tr>
<td class="root-name"><a href="{cn_url}">{_html.escape(root_name)}</a></td>
<td class="count" data-label="Sites">{t["sites"]}</td>
{pq_mark}
<td data-label="Algorithm">{_alg_pill(t["sigalg"])}</td>
<td class="eta-cell" data-label="PQ migration">{eta}</td>
</tr>""")

    # folded per-root site mapping (developer detail)
    by_root: dict[str, tuple[str, list]] = {}
    for r in latest.get("sites") or []:
        cn = r.get("root_cn") or "?"
        org = r.get("root_org") or "?"
        name = cn if cn != "?" else (org if org != "?" else "Unknown root")
        key = name if r.get("root_cn") else (r.get("issuer_dn") or "?")
        by_root.setdefault(key, (name, []))
        by_root[key][1].append(r["domain"])
    pq_kem_count = sum(1 for r in latest.get("sites") or [] if r.get("pq_kem"))
    groups = []
    for key, (name, sites) in sorted(by_root.items(), key=lambda kv: -len(kv[1][1])):
        chips = []
        for d in sorted(sites):
            row = next(r for r in latest["sites"] if r["domain"] == d)
            cls = "sitechip pq" if row.get("pq_kem") else "sitechip"
            mark = ' <span class="ok">✓</span>' if row.get("pq_kem") else ""
            tip = (f' title="post-quantum handshake: {_html.escape(str(row.get("kem") or "ML-KEM hybrid"), quote=True)}"'
                   if row.get("pq_kem") else "")
            chips.append(f'<span class="{cls}"{tip}>{_html.escape(d)}{mark}</span>')
        groups.append(f'<div class="sgroup"><b>{_html.escape(name)}</b>'
                      f'<span class="sgcount">{len(sites)}</span>{" ".join(chips)}</div>')
    kem_note = f' &middot; {pq_kem_count} PQ handshakes' if pq_kem_count else ""
    sitedrop = f"""
<details class="sitedrop card" open>
<summary>Sites behind each certificate <span class="chip-count">{tested} sites, {len(by_root)} roots{kem_note}</span></summary>
<p class="note">&#10003; marks a site that completed a post-quantum (ML-KEM
hybrid) TLS handshake during the audit; every root's signature is still RSA
or ECDSA.</p>
<div class="site-groups">
{''.join(groups)}
</div>
<p class="note">Developer detail: per-site chain data, CT log links and the full
audit trail ship in the repo's data files.</p>
</details>"""

    browsers_section = _browsers_section(latest.get("browsers") or []) \
        if latest.get("browsers") else ""

    body = f"""
<section class="card hero">
{f'<div class="badge failbadge">audit failed on {latest["audit_status"]["as_of"][:10]} &middot; showing last-good data</div>' if not latest.get("audit_status", {"ok": True}).get("ok", True) else ''}
<h1>{SITE}</h1>
{answer}
{grid}
<p class="note">as of {latest["as_of"][:10]}{untested_note}{unverified_note} &middot;
{s["distinct_roots"]} distinct roots &middot; one dot per audited site</p>
</section>
<section class="card statement">
{_statement(latest)}
</section>
{browsers_section}
<section class="card sites">
<h2>Root certificates behind the top {tested} sites</h2>
<div class="tablewrap">
<table>
<thead><tr><th>Root certificate</th><th class="num">Sites</th>{pq_head}<th>Algorithm</th><th>PQ migration</th></tr></thead>
<tbody>
{''.join(rows)}
</tbody>
</table>
</div>
<p class="note">"Unclear" means no public migration commitment was found as of
the review date. Algorithm pills show the signature family; hover for the
exact algorithm.</p>
</section>
{sitedrop}"""
    return base(SITE, body, latest["as_of"][:10], home=True,
                description=_PAGE_DESCRIPTIONS["home"])


_ROADMAP_BADGES = {"done": "done", "in progress": "inprogress", "planned": "planned"}


def _roadmap_section(steps: list) -> str:
    esc = lambda v, quote=False: _html.escape(str(v), quote=quote)
    dots = []
    rows = []
    for st in steps:
        cls = _ROADMAP_BADGES.get(str(st.get("status", "")).lower(), "planned")
        dots.append(f"""<li class="{cls}"><span class="dot"></span>
<span class="myear">{esc(st.get("date", ""))}</span>
<span class="mlabel">{esc(st.get("short") or st.get("title", ""))}</span></li>""")
        cite = (f'<a class="bcite" href="{esc(st.get("url", "#"), quote=True)}">source '
                f'{esc(st.get("citation_date") or "")}</a>') if st.get("url") else ""
        rows.append(f"""<li class="entry">
<div class="entry-head"><span class="date">{esc(st.get("date", ""))}</span>
<strong>{esc(st.get("title", ""))}</strong>
<span class="badge {cls}">{esc(st.get("status", ""))}</span>{cite}</div>
<p>{esc(st.get("summary", ""))}</p>
</li>""")
    return f"""
<section class="card roadmap">
<h2>Steps in progress</h2>
<ol class="mstones">
{''.join(dots)}
</ol>
<p class="note">The rough path to post-quantum root certificates, one step at
a time, each with its citation. Target dates are each organization's own
public target, not a commitment.</p>
<ul class="timeline">
{''.join(rows)}
</ul>
</section>"""


def timeline_page(entries: list, now, roadmap: list | None = None) -> str:
    from build import stale  # single source of truth for the 30-day rule

    entries = sorted(entries, key=lambda e: e.get("date", ""), reverse=True)
    rows = []
    for e in entries:
        esc = lambda v: _html.escape(str(v))
        url = _html.escape(str(e.get("url", "#")), quote=True)
        badges = ""
        if e.get("changed"):
            badges += ' <span class="badge changed">changed</span>'
        if stale(e.get("last_reviewed"), now):
            badges += ' <span class="badge warn">stale</span>'
        rows.append(f"""<li class="entry">
<div class="entry-head"><span class="date">{esc(e.get("date", "?"))}</span>
<strong>{esc(e.get("org", "?"))}</strong>
<span class="strength">{esc(e.get("claim_strength", ""))}</span>{badges}</div>
<a href="{url}">{esc(e.get("title", "(untitled)"))}</a>
<p>{esc(e.get("summary", ""))}</p>
</li>""")
    roadmap_html = _roadmap_section(roadmap) if roadmap else ""
    body = f"""
<section class="headline"><h1>Announcements &amp; timeline</h1>
<p class="note">Announcements and related reading: the context for the number
on the <a href="index.html">front page</a>.</p></section>
{roadmap_html}
<ul class="timeline">
{''.join(rows)}
</ul>"""
    return base(f"Announcements - {SITE}", body, f"{now.isoformat()}",
                description=_PAGE_DESCRIPTIONS["timeline"])


def methodology_page(latest: dict, status: dict | None = None) -> str:
    s = latest["summary"]
    body = f"""
<section class="card"><h1>Methodology</h1>
<p class="note">How the front-page counts are produced, why the anchored-root
count is pinned at zero, and where every claim comes from.</p></section>

<section class="card"><h2>What this page measures</h2>
<p>Root certificate authorities are the Web's digital notaries: a notary is a
trusted official who checks identities and signs papers, and a browser trusts
a website because one of these notaries vouched for it. So if a quantum
computer learns to fake a notary's seal, every site under it turns fakeable at
once, which is why the notaries, not the sites, are the signal worth watching.
The audit captures each top site's live TLS chain with
<code>openssl s_client -showcerts</code>, walks to the trust anchor, and
matches that anchor against Mozilla's root bundle. A site counts as
quantum-safe only when the trust path a PQ-capable browser verifies by default
anchors to a post-quantum trust anchor: a Merkle Tree certificate's tree-head
key or a PQ-signed root. A classical cross-sign next to a PQ anchor doesn't
count, because a quantum attacker forges the classical anchor and the chain
falls with it. Sites whose chain can't be captured are excluded from the
denominator (a partial run shows, for example, "0 / 97 &middot; 3 untestable"
rather than a silently padded zero), and chains whose issuer DN doesn't match
the bundle render as an
unverified anchor and stay out of the concentration stats.</p></section>

<section class="card"><h2>Why the anchored-root count is pinned at zero</h2>
<p>Chrome has no immediate plan to add traditional X.509 certificates
containing post-quantum cryptography to the Chrome Root Store (Feb 2026), so
under Chrome trust no such root can exist, and the ecosystem has split into
three competing paths: Merkle Tree Certificates (Chrome's bet, standardized in
the IETF PLANTS working group, with public MTC bootstrapping targeted Q1 2027
and Chrome Quantum-resistant Root Store requirements targeted Q3 2027), pure
ML-DSA X.509 chains, and composite signatures. So the anchored-root count should stay at
zero until at least 2027, likely longer. That is the finding, not a
bug.</p></section>

<section class="card"><h2>How the audit works</h2>
<p>Daily, the sample is composed from three ranked sources:
<a href="https://www.similarweb.com/top-websites/">SimilarWeb's top-50 traffic
ranking</a> seeds the list (fetched locally through a real browser and
committed, because the free page is bot-walled to plain HTTP);
<a href="https://radar.cloudflare.com/domains">Cloudflare Radar's top-500
most-traffic-ranked domains</a> extend it (deep but unordered); and the
<a href="https://downloads.majestic.com/majestic_million.csv">Majestic
Million</a> supplies rank order for the Radar set. Origins normalize to
IDNA-ASCII hostnames, adult-content domains are excluded, sites owned by the
same organization (or sharing a brand across TLDs: nginx.org and nginx.com are
one operator) are deduplicated so the sample stays diverse, and the first 50
sites have their chains captured, 12 concurrent workers, 12-second timeout
each, with one retry for transient failures. When the committed sample goes
stale, the audit falls back to Majestic alone and stamps the source on the
page. Root identification normalizes distinguished names (whitespace and "="
spacing squashed, components lowercased and sorted, so
<code>C = US, O = DigiCert Inc</code> matches <code>C=US,O=DigiCert Inc</code>)
or matches the served chain's authority-key identifier against the trust
store's subject-key identifiers, the same way a browser stops at the first
anchor it trusts, and looks them up in the bundle parsed from
<code>curl.se/ca/cacert.pem</code>. Post-quantum detection keys on ML-DSA
(OIDs 2.16.840.1.101.3.4.3.17&ndash;19) and SLH-DSA (.20&ndash;.21) plus the
name substrings mldsa, dilithium, slh and sphincs. Every root links to its
crt.sh entry so anyone can check the work.</p></section>

<section class="card"><h2>Browser verification</h2>
<p>The browser cards list the most-used browsers by global usage share
(StatCounter GlobalStats, reviewed monthly). Handshake status reflects ML-KEM
hybrid key exchange in stable releases. Certificate status reflects each root
program's public position on post-quantum roots today: none accepts PQ roots
in production stores yet. Chrome is piloting Merkle Tree
Certificates through its Quantum-resistant Root Program, Edge follows the
Chrome root program, Samsung Internet follows Chromium, and Safari and Firefox
have no public PQ root-store acceptance yet. Each card links its citation
when its maker has published one.</p></section>

<section class="card"><h2>When the audit fails</h2>
<p>Fail-soft by design: a run that captures under 80% of its sample exits
non-zero and the previous day's data stays live, with an "audit failed" badge
on the front page naming the date, because a red dashboard must never be a
broken dashboard. Partial runs still publish, with the untestable count shown
next to the answer line.</p></section>

<section class="card"><h2>Announcements and evidence</h2>
<p>The <a href="timeline.html">timeline</a> is curated weekly from an automated
Brave Search candidate scan plus human review. An entry may claim "announced"
only with a primary, dated, org-authored source: an official blog, official
docs, or an official standards-body position. Each entry carries a
claim-strength label (official blog &gt; official docs &gt; conference talk
&gt; credible press). Press-only claims display but can't flip a checkmark.
Today the audit found {s["distinct_roots"]} distinct roots behind
{s["tested"]} sites, {s["pq_anchored"]} of them post-quantum.</p></section>

<section class="card"><h2>Sources</h2>
<ul>
<li><a href="https://blog.google/security/cultivating-a-robust-and-efficient-quantum-safe-https/">Google Security Blog: Cultivating a robust and efficient quantum-safe HTTPS</a> (2026-02-27)</li>
<li><a href="https://www.chromium.org/Home/chromium-security/post-quantum-auth-roadmap/">Chromium: Post-Quantum HTTPS Authentication Roadmap</a> (2026-02-27)</li>
<li><a href="https://googlechrome.github.io/chromerootprogram/cqrp/testing/">Chrome Quantum-resistant Root Program (testing instructions)</a> (updated 2026-10-28)</li>
<li><a href="https://www.similarweb.com/top-websites/">SimilarWeb: Top Websites Ranking</a> (sample seed)</li>
<li><a href="https://radar.cloudflare.com/domains">Cloudflare Radar: Domain Rankings</a> (sample extension)</li>
<li><a href="https://downloads.majestic.com/majestic_million.csv">Majestic Million</a> (rank order, fallback sample)</li>
<li><a href="https://curl.se/ca/cacert.pem">Mozilla CA bundle (curl.se)</a>, the trust list anchors are matched against</li>
</ul></section>"""
    return base(f"Methodology - {SITE}", body, latest["as_of"])
