"""HTML templates for PQ Root Watch. Stdlib f-strings only, no client JS required."""

import html as _html

from audit.classify import is_pq_signature

SITE = "Are We Using Post Quantum Crypto Now?"

_PAGE_DESCRIPTIONS = {
    "home": ("Daily audit of the top 50 sites: post-quantum TLS handshakes are "
             "here, but are root certificates quantum-safe yet?"),
    "timeline": ("Dated announcements on the road to post-quantum root "
                 "certificates, each with a primary source."),
}

_SRC_GLYPH = ('<svg class="srcicon" viewBox="0 0 16 16" aria-hidden="true">'
              '<path d="M4.5 11.5 L11.5 4.5 M6 4.5 h5.5 v5.5" fill="none" '
              'stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>')

_WARN_GLYPH = ('<svg class="p256icon" viewBox="0 0 16 16" aria-hidden="true">'
               '<path d="M8 2 L14.2 13.4 H1.8 Z" fill="none" stroke="currentColor" '
               'stroke-width="1.6" stroke-linejoin="round"/>'
               '<path d="M8 5.6 V9.4" stroke="currentColor" stroke-width="1.6" '
               'stroke-linecap="round"/>'
               '<circle cx="8" cy="11.9" r="1" fill="currentColor"/></svg>')


def _src_link(url, date) -> str:
    """Corner citation: drawn arrow glyph linking the primary source."""
    if not url:
        return ""
    return (f'<a class="srclink" href="{_html.escape(str(url), quote=True)}" '
            f'title="source {_html.escape(str(date or ""))}">{_SRC_GLYPH}</a>')


def base(title: str, body: str, home: bool = False,
         description: str = "", timeline: bool = True) -> str:
    home_link = "" if home else '<a href="index.html">Home</a>'
    timeline_link = "" if not timeline else '<a href="timeline.html">Timeline</a>'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{description}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<link rel="icon" href="data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20viewBox='0%200%2032%2032'%3E%3Crect%20width='32'%20height='32'%20rx='7'%20fill='%230b0d10'/%3E%3Ccircle%20cx='11'%20cy='12'%20r='5'%20fill='%2346c783'/%3E%3Ccircle%20cx='21'%20cy='21'%20r='5'%20fill='none'%20stroke='%23e8ebef'%20stroke-width='2.5'/%3E%3C/svg%3E">
<link rel="stylesheet" href="style.css">
</head>
<body>
<main>
<header class="topnav">
{home_link}{timeline_link}
</header>
{body}
</main>
<footer>
<p>Code <span class="nw">MIT</span>, data <span class="nw">CC-BY-4.0</span>.
<a href="timeline.html">Timeline</a>
<a href="https://github.com/kdenhartog/arewepqcnow" aria-label="GitHub repository" class="ghlink"><svg class="ghicon" viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27s1.36.09 2 .27c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/></svg></a></p>
</footer>
</body>
</html>"""


_BROWSERS_PLAIN = {
    "pilot": "testing quantum-safe certificates; none accepted yet",
    "no": "no quantum-safe certificates accepted yet",
}


def _browsers_section(browsers: list) -> str:
    cards = []
    for b in browsers:
        kem = '<span class="half">✓ connections only</span>' if b.get("kem_ok") \
            else '<span class="notyet">connections not yet</span>'
        certs_full = _html.escape(str(b.get("certs") or "unknown"), quote=True)
        state = str(b.get("certs_state") or "")
        shown = _BROWSERS_PLAIN.get(state, str(b.get("certs") or "unknown"))
        state_cls = {"pilot": "warn", "no": "notyet"}.get(state, "")
        bcert_cls = f"bcert {state_cls}" if state_cls else "bcert"
        certs = (f'<span class="{bcert_cls}" title="{certs_full}">{_html.escape(shown)}</span>')
        cite = _src_link(b.get("citation_url"), b.get("citation_date"))
        cards.append(f"""<div class="bline">
<div class="bid"><span class="bname">{_html.escape(b["browser"])}</span>{cite}</div>
<div class="bkem">{kem}</div>
<div class="bcertwrap">{certs}</div>
</div>""")
    return f"""
<section class="card browsers">
<h2>Can your browser verify post-quantum?</h2>
<p class="note">Whether each browser already makes quantum-safe connections,
and where it stands on quantum-safe certificates.</p>
<div class="blist">
{''.join(cards)}
</div>
</section>"""


def index_page(latest: dict) -> str:
    s = latest["summary"]
    tested, pq = s["tested"], s["pq_anchored"]
    sites = latest.get("sites") or []
    pk = sum(1 for r in sites if r.get("pq_kem"))
    top_roots = s["top_roots"]
    status_by_cn = {e["root_cn"]: e for e in latest.get("root_status") or []}
    any_pq = any(is_pq_signature(t["sigalg"]) for t in top_roots)
    pq_head = '<th>PQ-signed?</th>' if any_pq else ""
    any_p256 = any(t.get("p256") for t in top_roots)

    # hero: two dominant numbers with in-place definitions, then the takeaway
    pk_pct = round(pk / tested * 100) if tested else 0
    pq_pct = round(pq / tested * 100) if tested else 0

    def state(n):
        return "zero" if n == 0 else ("full" if n >= tested else "partial")

    pk_state, pq_state = state(pk), state(pq)
    stats = (f'<div class="stats">'
             f'<div class="stat"><div class="bignum {pk_state}">{pk}<span class="den"> / {tested}</span></div>'
             f'<div class="slabel">quantum-safe connections'
             f'<span class="ssub">the scrambling that hides what you send</span></div>'
             f'<div class="meter" aria-hidden="true" data-state="{pk_state}">'
             f'<span class="meter-fill" style="width:{pk_pct}%"></span></div></div>'
             f'<div class="stat"><div class="bignum {pq_state}">{pq}<span class="den"> / {tested}</span></div>'
             f'<div class="slabel">quantum-safe certificates'
             f'<span class="ssub">the site\'s notary seal; a quantum computer could forge it</span></div>'
             f'<div class="meter" aria-hidden="true" data-state="{pq_state}">'
             f'<span class="meter-fill" style="width:{pq_pct}%"></span></div></div>'
             f'</div>')
    why = ('<p class="why">Quantum-safe connections are the part of HTTPS that '
           'keeps your messages private. What you send stays between you and '
           'the site, and no one else. But private is not the same as real. '
           'You also have to know the site is who it says it is. That takes '
           'quantum-safe certificates. One day, a quantum computer could forge '
           'one and pretend to be your bank, your email, any site. And that '
           'fake server controls the connection too. It could fake the '
           'quantum-safe part, or quietly leave it out, and you could not tell '
           'the difference. That is why the second meter matters most. It '
           'shows how close the Web is to shutting that door. The timeline '
           'tracks who has committed to what.</p>') if not pq else \
          (f'<p class="why">Quantum-safe connections are the part of HTTPS that '
           'keeps your messages private. What you send stays between you and '
           'the site, and no one else. But private is not the same as real. '
           'You also have to know the site is who it says it is. That takes '
           f'quantum-safe certificates, and {pq} of {tested} sites now have '
           'them. Until every site does, the rest can\'t prove their '
           'connections are real: an impostor could fake one or quietly '
           'weaken it, and you could not tell the difference. That is why the '
           'second meter matters most. It shows how close the Web is to '
           'shutting that door. The timeline tracks who has committed to '
           'what.</p>')

    ordered = sorted(sites, key=lambda r: (
        0 if (r.get("pq_kem") and r.get("pq")) else (1 if r.get("pq_kem") else 2),
        r.get("domain") or ""))
    dots = []
    for r in ordered:
        if r.get("pq_kem") and r.get("pq"):
            cls, state = "dot full", "quantum-safe connection and root"
        elif r.get("pq_kem"):
            cls, state = "dot half", "quantum-safe connection, classical root"
        else:
            cls, state = "dot", "not yet"
        dom = _html.escape(str(r.get("domain") or ""), quote=True)
        dots.append(f'<span class="{cls}" title="{dom}: {state}" data-d="{dom}"></span>')
    if sites:
        full = sum(1 for r in sites if r.get("pq_kem") and r.get("pq"))
        keyline = ('<p class="gridkey">each dot is one website: '
                   '<span class="keydot half"></span> quantum-safe connection only, '
                   '<span class="keydot full"></span> connection and root, '
                   '<span class="keydot"></span> not yet</p>')
        aria = (f'{pk} of {tested} websites have quantum-safe connections; '
                f'each dot is one website: {pk - full} with quantum-safe connections only, '
                f'{full} also anchored by a quantum-safe root, {len(sites) - pk} not yet.')
        grid = (f'<div class="dotgrid" role="img" aria-label="{_html.escape(aria, quote=True)}">'
                + "".join(dots) + '</div>' + keyline)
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
            year = f'<span title="{eta_full}">{eta_year}</span>' if eta_full else eta_year
            eta = f'{year} {_src_link(st.get("citation_url"), st.get("citation_date"))}'.rstrip()
        elif st:
            eta = '<span class="unclear" title="no public commitment">Unclear</span>'
        else:
            eta = '<span class="unclear" title="no public commitment found">Unclear</span>'
        pq_mark = ""
        if any_pq:
            pq_mark = ('<td data-label="PQ-signed?">' +
                       ('<span class="ok">✓</span>' if is_pq_signature(t["sigalg"])
                        else '<span class="bad">✗</span>') + '</td>')
        p256_date = ""
        if t.get("p256"):
            # Chrome's P-256 sunset supersedes any quantum migration ETA here
            p256_date = (f'<a class="p256mark" '
                         f'href="https://blog.google/security/keeping-https-connections-safe-in-chrome/" '
                         f'title="Every observed chain behind this root uses an ECDSA P-256 CA key, '
                         f'which Chrome stops trusting on March 15, 2027">'
                         f'{_WARN_GLYPH} Deprecated 03/15/2027 {_SRC_GLYPH}</a>')
            eta = p256_date
        rows.append(f"""<tr>
<td class="root-name"><a href="{cn_url}">{_html.escape(root_name)}</a></td>
<td class="count" data-label="Sites">{t["sites"]}</td>
{pq_mark}
<td class="eta-cell" data-label="Quantum-safe plans">{eta}</td>
</tr>""")

    p256_note = ""
    if any_p256:
        p256_note = (f'<br>{_WARN_GLYPH} Deprecated 03/15/2027: every observed chain '
                     f'behind this root uses an ECDSA P-256 CA key, which Chrome '
                     f'stops trusting that day'
                     f' {_src_link("https://blog.google/security/keeping-https-connections-safe-in-chrome/", "2026-12-03")}')

    p256_sitenote = ""
    if any(r.get("ca_p256") for r in latest.get("sites") or []):
        p256_sitenote = (f'<br>{_WARN_GLYPH} chain uses an ECDSA P-256 CA key: '
                         f'Chrome interstitial after March 15, 2027'
                         f' {_src_link("https://blog.google/security/keeping-https-connections-safe-in-chrome/", "2026-12-03")}')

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
            tips = []
            if row.get("pq_kem"):
                tips.append(f'post-quantum handshake: '
                            f'{_html.escape(str(row.get("kem") or "ML-KEM hybrid"), quote=True)}')
            if row.get("ca_p256"):
                tips.append("chain uses an ECDSA P-256 CA key: Chrome interstitial "
                            "after March 15, 2027")
            tip = f' title="{_html.escape("; ".join(tips), quote=True)}"' if tips else ""
            warn = _WARN_GLYPH if row.get("ca_p256") else ""
            chips.append(f'<span class="{cls}"{tip}>{_html.escape(d)}{mark}{warn}</span>')
        groups.append(f'<div class="sgroup"><b>{_html.escape(name)}</b>'
                      f'<span class="sgcount">{len(sites)}</span>{" ".join(chips)}</div>')
    kem_note = f', {pq_kem_count} quantum-safe connections' if pq_kem_count else ""
    sitedrop = f"""
<details class="sitedrop card" open>
<summary>Sites behind each certificate <span class="chip-count">{tested} sites, {len(by_root)} roots{kem_note}</span></summary>
<p class="note">&#10003; means the site used a quantum-safe connection during
the audit. Its certificate is still traditional.{p256_sitenote}</p>
<div class="site-groups">
{''.join(groups)}
</div>
<p class="note">Developer detail: per-site chain data, CT log links and the full
audit trail ship in the repo's data files.</p>
</details>"""

    browsers_section = _browsers_section(latest.get("browsers") or []) \
        if latest.get("browsers") else ""

    verdict = ("Connections: yes, since 2024. Certificates: no; browsers do not "
               "accept a quantum-safe root yet.") if not pq else \
              (f"Connections: yes, since 2024. Certificates: yes for {pq} of "
               f"{tested} sites and counting.")
    body = f"""
<section class="hero">
{f'<div class="badge failbadge">audit failed on {latest["audit_status"]["as_of"][:10]}; showing last-good data</div>' if not latest.get("audit_status", {"ok": True}).get("ok", True) else ''}
<h1>Are we using <b>post-quantum</b> crypto now?</h1>
<p class="verdict">{verdict}</p>
{stats}
{why}
{grid}
</section>
{browsers_section}
<section class="card sites">
<h2>Root certificates behind the top {tested} sites</h2>
<div class="tablewrap">
<table>
<thead><tr><th>Root certificate</th><th class="num">Sites</th>{pq_head}<th>Quantum-safe plans</th></tr></thead>
<tbody>
{''.join(rows)}
</tbody>
</table>
</div>
<p class="note">{s["distinct_roots"]} distinct roots behind the {tested} sites.
"Unclear" means no public plan to switch has been announced.{p256_note}</p>
</section>
{sitedrop}"""
    return base(SITE, body, home=True,
                description=_PAGE_DESCRIPTIONS["home"])


_ROADMAP_BADGES = {"done": "done", "in progress": "inprogress", "planned": "planned"}


def _roadmap_section(steps: list) -> str:
    esc = lambda v, quote=False: _html.escape(str(v), quote=quote)
    rows = []
    for st in steps:
        cls = _ROADMAP_BADGES.get(str(st.get("status", "")).lower(), "planned")
        cite = _src_link(st.get("url"), st.get("citation_date"))
        rows.append(f"""<li class="entry {cls}">
<span class="dot"></span>
<div class="entry-head"><span class="date">{esc(st.get("date", ""))}</span>
<strong>{esc(st.get("title", ""))}</strong>{cite}</div>
<p>{esc(st.get("summary", ""))}</p>
</li>""")
    key = ('<p class="gridkey">each dot is one step: '
           '<span class="keydot done"></span> done, '
           '<span class="keydot inprogress"></span> in progress, '
           '<span class="keydot planned"></span> planned</p>')
    return f"""
<section class="card roadmap">
<h2>Steps in progress</h2>
{key}
<ol class="timeline milestones">
{''.join(rows)}
</ol>
</section>"""


def timeline_page(entries: list, roadmap: list | None = None) -> str:
    entries = sorted(entries, key=lambda e: e.get("date", ""), reverse=True)
    rows = []
    for e in entries:
        esc = lambda v: _html.escape(str(v))
        url = _html.escape(str(e.get("url", "#")), quote=True)
        badges = ' <span class="badge changed">changed</span>' if e.get("changed") else ""
        rows.append(f"""<li class="entry">
<a href="{url}">{esc(e.get("title", "(untitled)"))}</a>
<div class="entry-head"><span class="date">{esc(e.get("date", "?"))}</span>
<strong>{esc(e.get("org", "?"))}</strong>
<span class="strength">{esc(e.get("claim_strength", ""))}</span>{badges}</div>
<p>{esc(e.get("summary", ""))}</p>
</li>""")
    roadmap_html = _roadmap_section(roadmap) if roadmap else ""
    body = f"""
<section class="headline"><h1>Announcements &amp; timeline</h1>
<p class="lead">Attacks on today's cryptography are why this page exists. The
organizations that run the Web's trust system announce their post-quantum
plans first, and what they do sets the pace for everyone else.</p></section>
{roadmap_html}
<section class="announcements"><h2>Announcements</h2>
<ul class="timeline">
{''.join(rows)}
</ul></section>"""
    return base(f"Announcements - {SITE}", body, timeline=False,
                description=_PAGE_DESCRIPTIONS["timeline"])
