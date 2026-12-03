"""HTML templates for PQ Root Watch. Stdlib f-strings only, no client JS required."""

import html as _html

from audit.classify import is_pq_signature

CHROME_QUOTE = ("Chrome has no immediate plan to add traditional X.509 certificates "
                "containing post-quantum cryptography to the Chrome Root Store.")

def _statement(latest: dict) -> str:
    return f"""<p>Millions of websites share one thing: their security depends on
a small group of root certificates. A root certificate works like a digital
notary &mdash; a trusted official who checks identities and signs papers
others can rely on. A browser trusts a website because one of these
digital notaries vouched for it. So watching the notaries shows how the Web is
doing on its move to post-quantum security, and helps anyone check that their
favorite sites are protected. Chrome has said it has no immediate plan to
accept post-quantum versions of these certificates (February 2026). That is
why the score above is zero for now.</p>"""

METHOD_NOTE = ("How we measure: each site's TLS chain is captured live; the anchor "
               "is identified against the Mozilla root bundle; a site counts as "
               "quantum-safe only when the trust path a PQ-capable browser verifies by "
               "default anchors to a post-quantum trust anchor. Sites whose chain "
               "cannot be captured are excluded from the denominator and listed as "
               "untestable. Full details on the methodology page.")


def base(title: str, body: str, updated: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<main>
{body}
</main>
<footer>
<p>Last updated: {updated} &middot; Code: MIT &middot; Data: CC-BY-4.0 &middot;
<a href="methodology.html">Methodology</a> &middot;
<a href="timeline.html">Announcements</a></p>
</footer>
</body>
</html>"""


def index_page(latest: dict) -> str:
    s = latest["summary"]
    tested, pq = s["tested"], s["pq_anchored"]
    pct = (pq / tested * 100) if tested else 0.0
    untestable = s.get("untestable", [])
    untested_note = (f" &middot; {len(untestable)} untestable" if untestable else "")
    status_by_cn = {e["root_cn"]: e for e in latest.get("root_status") or []}
    rows = []
    for t in s["top_roots"]:
        st = status_by_cn.get(t["cn"])
        pq_mark = '<span class="ok">✓ PQ</span>' if is_pq_signature(t["sigalg"]) else '<span class="bad">✗ classical</span>'
        root_name = t["cn"] if t["cn"] != "?" else (t["org"] if t["org"] != "?" else "Unknown root")
        cn_url = f"https://crt.sh/?q={_html.escape(root_name, quote=True)}"
        if st and st.get("eta"):
            cite = (f' &mdash; <a href="{_html.escape(st["citation_url"], quote=True)}">'
                    f'announcement {_html.escape(str(st.get("citation_date") or ""))}</a>') if st.get("citation_url") else ""
            eta = f'ETA {_html.escape(str(st["eta"]))}{cite}'
        elif st:
            eta = (f'<span class="badge warn">Unclear</span> no public commitment '
                   f'(reviewed {_html.escape(str(st.get("last_reviewed") or ""))})')
        else:
            eta = '<span class="badge warn">Unclear</span> no public commitment found'
        rows.append(f'<tr><td class="root-name"><a href="{cn_url}">{_html.escape(root_name)}</a></td>'
                    f'<td class="count">{t["sites"]}</td><td>{pq_mark}</td>'
                    f'<td>{_html.escape(t["sigalg"])}</td><td>{eta}</td></tr>')
    top_roots = s["top_roots"]
    top_note = (f' &middot; top: {_html.escape(top_roots[0]["cn"])} ({top_roots[0]["sites"]})'
                if top_roots else "")
    unverified = s.get("unverified_anchors") or []
    unverified_note = (f' &middot; {len(unverified)} unverified' if unverified else "")
    body = f"""
<section class="card hero">
{f'<div class="badge failbadge">audit failed on {latest["audit_status"]["as_of"][:10]} &mdash; showing last-good data</div>' if not latest.get("audit_status", {"ok": True}).get("ok", True) else ''}
<h1>Are the web's trust anchors quantum-safe yet?</h1>
<div class="score">{pq} / {tested}</div>
<div class="bar" role="img" aria-label="post-quantum anchored share of top sites">
<div class="bar-fill" style="width: {pct:g}%"></div></div>
<p class="note">as of {latest["as_of"][:10]}{untested_note}{unverified_note} &middot; {s["distinct_roots"]} roots{top_note}</p>
</section>
<section class="card statement">
{_statement(latest)}
</section>
<section class="card sites">
<h2>Root certificates behind the top 50 sites</h2>
<table>
<thead><tr><th>Root certificate</th><th>Sites relying on it</th><th>PQC ready?</th><th>Algorithm</th><th>Migration ETA</th></tr></thead>
<tbody>
{''.join(rows)}
</tbody>
</table>
<p class="note">Per-site chains (with CT log links) remain available in
<a href="https://github.com/">the repo's data files</a>; "Unclear" means no
public migration commitment was found as of the review date.</p>
</section>"""
    return base("PQ Root Watch", body, latest["as_of"][:10])


def timeline_page(entries: list, now) -> str:
    from build import stale  # single source of truth for the 30-day rule

    entries = sorted(entries, key=lambda e: e.get("date", ""), reverse=True)
    rows = []
    for e in entries:
        badges = ""
        if e.get("changed"):
            badges += ' <span class="badge changed">changed</span>'
        if stale(e.get("last_reviewed"), now):
            badges += ' <span class="badge warn">stale</span>'
        strength = e.get("claim_strength", "")
        esc = lambda v: _html.escape(str(v))
        url = _html.escape(str(e.get("url", "#")), quote=True)
        rows.append(f"""<li class="entry">
<div class="entry-head"><span class="date">{esc(e.get("date", "?"))}</span>
<strong>{esc(e.get("org", "?"))}</strong>
<span class="strength">{esc(strength)}</span>{badges}</div>
<a href="{url}">{esc(e.get("title", "(untitled)"))}</a>
<p>{esc(e.get("summary", ""))}</p>
</li>""")
    body = f"""
<section class="headline"><h1>Announcements &amp; timeline</h1>
<p class="note">Announcements and related reading &mdash; the context for the
number on the <a href="index.html">front page</a>.</p></section>
<ul class="timeline">
{''.join(rows)}
</ul>"""
    return base("Announcements - PQ Root Watch", body, f"{now.isoformat()}")


def methodology_page(latest: dict, status: dict | None = None) -> str:
    s = latest["summary"]
    body = f"""
<section class="card"><h1>Methodology</h1>
<p class="note">How the front-page number is produced, why it is pinned at zero,
and where every claim comes from.</p></section>

<section class="card"><h2>What this page measures</h2>
<p>Root certificate authorities are the Web's digital notaries: a notary is a
trusted official who checks identities and signs papers, and a browser trusts a
website because one of these notaries vouched for it. So if a quantum computer
learns to fake a notary's seal, every site under it turns fakeable at once
&mdash; which is why the notaries, not the sites, are the signal worth
watching. The audit captures each top site's live TLS chain with
<code>openssl s_client -showcerts</code>, walks to the trust anchor, and matches
that anchor against Mozilla's root bundle. A site counts as quantum-safe only
when the trust path a PQ-capable browser verifies by default anchors to a
post-quantum trust anchor &mdash; a Merkle Tree certificate's tree-head key or a
PQ-signed root; a classical cross-sign next to a PQ anchor doesn't count,
because a quantum attacker forges the classical anchor and the chain falls with
it. Sites whose chain can't be captured are excluded from the denominator (you
see "0 / 97 &middot; 3 untestable" rather than a silently padded zero), and
chains whose issuer DN doesn't match the bundle render as an
<b>unverified anchor</b> and stay out of the concentration stats.</p></section>

<section class="card"><h2>Why the headline is pinned at zero</h2>
<p>Chrome has no immediate plan to add traditional X.509 certificates containing
post-quantum cryptography to the Chrome Root Store (Feb 2026), so under Chrome
trust no such root can exist, and the ecosystem has split into three competing
paths: Merkle Tree Certificates (Chrome's bet, standardized in the IETF PLANTS
working group, with public MTC bootstrapping targeted Q1 2027 and Chrome
Quantum-resistant Root Store requirements targeted Q3 2027), pure ML-DSA X.509
chains, and composite signatures. So the headline should stay at zero until at
least 2027 &mdash; likely longer. That is the finding, not a bug.</p></section>

<section class="card"><h2>How the audit works</h2>
<p>Daily, the sample is composed from three ranked sources:
<a href="https://www.similarweb.com/top-websites/">SimilarWeb's top-50 traffic
ranking</a> seeds the list (fetched locally through a real browser and
committed &mdash; the free page is bot-walled to plain HTTP);
<a href="https://radar.cloudflare.com/domains">Cloudflare Radar's top-500
most-traffic-ranked domains</a> extend it (deep but unordered); and the
<a href="https://downloads.majestic.com/majestic_million.csv">Majestic
Million</a> supplies rank order for the Radar set. Origins normalize to
IDNA-ASCII hostnames, adult-content domains are excluded, sites owned by the
same organization (or sharing a brand across TLDs &mdash; nginx.org and
nginx.com are one operator) are deduplicated so the sample stays diverse, and
the first 50 sites have their chains captured &mdash; 12 concurrent workers,
12-second timeout each. When the committed sample goes stale, the audit falls
back to Majestic alone and stamps the source on the page. Root identification
normalizes distinguished names (whitespace and "=" spacing squashed,
components lowercased and sorted, so
<code>C = US, O = DigiCert Inc</code> matches <code>C=US,O=DigiCert Inc</code>)
or matches the served chain's authority-key identifier against the trust
store's subject-key identifiers &mdash; the same way a browser stops at the
first anchor it trusts &mdash; and looks them up in the bundle parsed from
<code>curl.se/ca/cacert.pem</code>. Post-quantum detection keys on ML-DSA (OIDs
2.16.840.1.101.3.4.3.17&ndash;19) and SLH-DSA (.20&ndash;.21) plus the name
substrings mldsa, dilithium, slh and sphincs. Every root links to its crt.sh
entry so anyone can check the work.</p></section>

<section class="card"><h2>When the audit fails</h2>
<p>Fail-soft by design: a run that captures under 80% of its sample exits
non-zero and the previous day's data stays live, with an "audit failed" badge
on the front page naming the date &mdash; because a red dashboard must never
be a broken dashboard. Partial runs still publish, with the untestable count
shown
next to the headline.</p></section>

<section class="card"><h2>Announcements and evidence</h2>
<p>The <a href="timeline.html">timeline</a> is curated weekly from an automated
Brave Search candidate scan plus human review. An entry may claim "announced"
only with a primary, dated, org-authored source &mdash; official blog, official
docs, or an official standards-body position &mdash; and each entry carries a
claim-strength label (official blog &gt; official docs &gt; conference talk
&gt; credible press). Press-only claims display but can't flip a checkmark.
Today the audit found {s["distinct_roots"]} distinct roots behind
{s["tested"]} sites, {s["pq_anchored"]} of them post-quantum.</p></section>

<section class="card"><h2>Sources</h2>
<ul>
<li><a href="https://blog.google/security/cultivating-a-robust-and-efficient-quantum-safe-https/">Google Security Blog: Cultivating a robust and efficient quantum-safe HTTPS</a> (2026-02-27)</li>
<li><a href="https://www.chromium.org/Home/chromium-security/post-quantum-auth-roadmap/">Chromium: Post-Quantum HTTPS Authentication Roadmap</a> (2026-02-27)</li>
<li><a href="https://googlechrome.github.io/chromerootprogram/cqrp/testing/">Chrome Quantum-resistant Root Program &mdash; testing instructions</a> (updated 2026-10-28)</li>
<li><a href="https://curl.se/ca/cacert.pem">Mozilla CA bundle (curl.se)</a> &mdash; the trust list anchors are matched against</li>
</ul></section>"""
    return base("Methodology - PQ Root Watch", body, latest["as_of"])
