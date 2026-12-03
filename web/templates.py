"""HTML templates for PQ Root Watch. Stdlib f-strings only, no client JS required."""

CHROME_QUOTE = ("Chrome has no immediate plan to add traditional X.509 certificates "
                "containing post-quantum cryptography to the Chrome Root Store.")

STATEMENT = f"""
<p>A root certificate is the web's trust anchor &mdash; forge one, and every chain
under it falls silently. Every anchor the top sites use is still classical:
{CHROME_QUOTE.replace("Chrome has no immediate plan", "Chrome has <em>no immediate plan</em>", 1).rstrip(".")}
&nbsp;(Feb 2026), so this number stays pinned at zero until a quantum-resistant root
store ships. Measured daily from live connections &mdash; words are not actions.</p>
"""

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
    rows = []
    for r in latest["sites"]:
        if r.get("unverified"):
            anchor = f'<span class="badge warn">unverified anchor</span> <code>{r.get("issuer_dn", "?")}</code>'
        else:
            pq_mark = '<span class="ok">✓ PQ</span>' if r["pq"] else '<span class="bad">✗ classical</span>'
            anchor = f'<a href="{r["ct_url"]}">{r["root_cn"]}</a> &middot; {r["root_org"]} &middot; {r["root_sigalg"]} {pq_mark}'
        rows.append(f'<tr><td class="domain">{r["domain"]}</td><td>{r.get("org") or "—"}</td><td>{anchor}</td></tr>')
    top = s["top_roots"][0]
    body = f"""
<section class="card hero">
<h1>Are the web's trust anchors quantum-safe yet?</h1>
<div class="score">{pq} / {tested}</div>
<div class="bar" role="img" aria-label="post-quantum anchored share of top sites">
<div class="bar-fill" style="width: {pct:g}%"></div></div>
<p class="note">of the top sites rest on a post-quantum trust anchor
(as of {latest["as_of"]}{untested_note})</p>
<p class="callout"><b>{s["distinct_roots"]} distinct root certificates</b> anchor
the top {tested} sites tested. The largest, <b>{top["cn"]}</b>
({top["org"]}), covers {top["sites"]} of them.</p>
</section>
<section class="card statement">
{STATEMENT}
</section>
<section class="card sites">
<h2>Per-site audit</h2>
<table>
<thead><tr><th>Site</th><th>Owner</th><th>Trust anchor</th></tr></thead>
<tbody>
{''.join(rows)}
</tbody>
</table>
</section>"""
    return base("PQ Root Watch", body, latest["as_of"])


def timeline_page(entries: list, now) -> str:
    from build import stale  # single source of truth for the 30-day rule

    rows = []
    for e in entries:
        badges = ""
        if e.get("changed"):
            badges += ' <span class="badge changed">changed</span>'
        if stale(e.get("last_reviewed"), now):
            badges += ' <span class="badge warn">stale</span>'
        strength = e.get("claim_strength", "")
        rows.append(f"""<li class="entry">
<div class="entry-head"><span class="date">{e.get("date", "?")}</span>
<strong>{e.get("org", "?")}</strong>
<span class="strength">{strength}</span>{badges}</div>
<a href="{e.get("url", "#")}">{e.get("title", "(untitled)")}</a>
<p>{e.get("summary", "")}</p>
</li>""")
    body = f"""
<section class="headline"><h1>Announcements &amp; timeline</h1>
<p class="note">Dated, sourced announcements &mdash; words, not actions. The number
on the <a href="index.html">front page</a> is measured from live connections
daily; this timeline is context for reading it. Badges flag entries changed
after publication or not human-reviewed in over 30 days.</p></section>
<ul class="timeline">
{''.join(rows)}
</ul>"""
    return base("Announcements - PQ Root Watch", body, f"{now.isoformat()}")
