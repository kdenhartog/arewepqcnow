from datetime import date

from build import render_index, render_methodology, render_timeline
from tests.conftest import three_host_result


def _pq_handshakes(latest):
    return sum(1 for r in latest["sites"] if r.get("pq_kem"))


def test_index_leads_with_two_hero_numbers():
    latest = three_host_result()
    html = render_index(latest)
    s = latest["summary"]
    pk = _pq_handshakes(latest)
    # two dominant stats, not prose: handshake count leads, pinned-at-zero count second
    assert html.count('class="stat"') == 2
    # .num is taken by table headers; the hero figures use .bignum
    assert f'<div class="bignum pass">{pk}<span class="den"> / {s["tested"]}</span></div>' in html
    assert f'<div class="bignum">{s["pq_anchored"]}<span class="den"> / {s["tested"]}</span></div>' in html
    # 8th-grade labels: what the number is, in plain words, under the number
    assert "quantum-safe connections" in html
    assert "quantum-safe certificates" in html
    # each term is defined in place, right under its number, no prior knowledge assumed
    assert "hides what you send" in html
    assert "ID card" in html
    # the key takeaway statement lives in the hero
    assert "the step that is left" in html
    # the pin-at-zero explanation lives in the hero, one plain sentence
    assert "stays at 0" in html
    assert "as of" in html.lower()
    assert 'class="bar"' not in html and 'class="score"' not in html
    # no duplicate prose card restating the hero
    assert 'class="card statement"' not in html
    assert "notary" not in html.lower()


def test_index_dotgrid_one_dot_per_site_binary_states():
    latest = three_host_result()
    html = render_index(latest)
    # one quiet dot per captured site: solid/hollow only, no rainbow legend
    assert html.count('class="dot ') + html.count('class="dot"') == latest["summary"]["tested"]
    assert 'class="dot"' in html                      # hollow: not quantum-safe
    assert 'class="keydot on"' in html and 'class="keydot"' in html
    assert "each dot is one website" in html
    assert "quantum-safe" in html and "not yet" in html
    assert 'class="dot c1"' not in html and 'class="swatch' not in html


def test_index_dotgrid_marks_pq_handshakes_solid():
    latest = three_host_result()
    latest["summary"]["top_roots"] = []   # neutralize root-rank ordering
    for r in latest["sites"]:
        r["pq_kem"] = r["domain"] == "ok.example"
    html = render_index(latest)
    assert 'class="dot pq"' in html
    # the strip reads as a bar: solid dots lead, hollow dots trail (domain order
    # alone would put the hollow mystery.example first)
    assert html.index('class="dot pq"') < html.index('class="dot"')
    assert f'{_pq_handshakes(latest)} quantum-safe connections' in html


def test_root_table_pq_column_only_when_a_root_is_pq():
    latest = three_host_result()
    html = render_index(latest)
    # no column of sixteen identical marks: the header states the finding instead
    assert "PQ-signed?" not in html
    assert html.count(">✗</span>") == 0
    latest["summary"]["top_roots"][0]["sigalg"] = "mldsa44"
    html = render_index(latest)
    assert "PQ-signed?" in html
    assert ">✓</span>" in html


def test_root_table_rows_counts_eta_and_mobile_labels():
    latest = three_host_result()
    s = latest["summary"]
    latest["root_status"] = [
        {"root_cn": s["top_roots"][0]["cn"], "eta": "2029 (plan)", "last_reviewed": "2026-12-03",
         "citation_url": "https://example.com/digicert-plan", "citation_date": "2026-05-28"},
    ]
    html = render_index(latest)
    # one row per distinct root, plain reliance counts, cited ETA, Unclear fallback
    assert html.count('<td class="root-name">') == s["distinct_roots"]
    for t in s["top_roots"]:
        assert f'>{t["sites"]}</td>' in html
    assert "https://example.com/digicert-plan" in html
    assert "Unclear" in html
    # stacked mobile table labels every value
    assert 'data-label="Sites"' in html
    assert 'data-label="Quantum-safe plans"' in html
    # no algorithm column: RSA/ECDSA is cryptographer detail; crt.sh carries it
    assert 'data-label="Algorithm"' not in html and '>Algorithm<' not in html
    assert 'class="alg' not in html
    # ETA is plain text, not another colored pill; citation is an icon link
    assert 'eta-yes' not in html and 'eta-unclear' not in html
    assert 'class="srclink"' in html
    # the concentration count moved out of the hero into the table's note
    assert f'{s["distinct_roots"]} distinct roots' in html


def test_topnav_replaces_menu_and_pages_carry_meta():
    latest = three_host_result()
    html = render_index(latest)
    assert 'class="topnav"' in html
    assert '<details class="menu"' not in html
    assert 'name="description"' in html
    for other in (render_timeline([], now=date(2026, 12, 3)), render_methodology(latest, None)):
        assert 'name="description"' in other


def test_statement_is_layered_for_a_general_reader():
    html = render_index(three_host_result())
    # the notary analogy lives on the methodology page; the front page links to it
    assert "notary" not in html.lower()
    assert "methodology.html" in html


def test_index_shows_audit_failed_badge_only_on_failure():
    latest = three_host_result()
    assert "audit failed" not in render_index(latest)
    latest["audit_status"] = {"ok": False, "as_of": "2026-12-03T00:00:00+00:00", "tested": 12}
    assert "audit failed on 2026-12-03" in render_index(latest)


def test_index_escapes_remote_derived_values():
    latest = three_host_result()
    latest["summary"]["top_roots"][0]["cn"] = "<script>Evil Root</script>"
    latest["root_status"] = [{"root_cn": "<script>Evil Root</script>",
                              "eta": "<script>eta</script>",
                              "citation_url": "https://example.com/a", "citation_date": "2026-05-28"}]
    html = render_index(latest)
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_index_survives_empty_top_roots():
    latest = three_host_result()
    s = latest["summary"]
    html = render_index(latest)
    assert f'{s["distinct_roots"]} distinct roots' in html
    latest["summary"]["top_roots"] = []
    html2 = render_index(latest)  # must not raise IndexError
    assert f'{s["distinct_roots"]} distinct roots' in html2


def test_index_omits_ct_link_when_fingerprint_missing():
    latest = three_host_result()
    for r in latest["sites"]:
        if r["domain"] == "ok.example":
            r["ct_url"] = None
    html = render_index(latest)
    assert "crt.sh/?q=None" not in html


def test_browsers_section_renders_full_text_and_citations():
    latest = three_host_result()
    latest["browsers"] = [
        {"browser": "Chrome", "engine": "Chromium", "tls": "BoringSSL", "share": 66.5,
         "kem": "ML-KEM hybrid on by default", "kem_ok": True,
         "certs": "Merkle Tree pilot (CQRP); no PQ X.509 roots", "certs_state": "pilot",
         "citation_url": "https://www.chromium.org/Home/chromium-security/post-quantum-auth-roadmap/",
         "citation_date": "2026-02-27", "last_reviewed": "2026-12-03"},
        {"browser": "Safari", "engine": "WebKit", "tls": "Apple CoreTLS", "share": 17.5,
         "kem": "ML-KEM hybrid on by default",
         "kem_ok": True, "certs": "no PQ root acceptance yet", "certs_state": "no",
         "citation_url": "", "citation_date": "", "last_reviewed": "2026-12-03"},
    ]
    html = render_index(latest)
    # aligned rows, not equal-height cards: variable status text must not stretch gaps
    assert html.count('class="bline"') == 2
    assert 'class="bcard"' not in html
    assert "Chrome" in html and "Safari" in html
    assert "66%" not in html  # usage shares are not published
    # no cryptographer detail on the general page: engine/TLS stacks and algorithm
    # names stay in the data files and methodology
    assert "BoringSSL" not in html and "CoreTLS" not in html
    assert "ML-KEM" not in html
    assert 'quantum-safe ✓' in html
    # status text is plain words; the precise wording rides in the title attribute
    assert "testing quantum-safe certificates; none accepted yet" in html
    assert "no quantum-safe certificates accepted yet" in html
    assert 'title="Merkle Tree pilot (CQRP); no PQ X.509 roots"' in html
    # citations live in the card's top-right corner, not inline under the status text
    assert 'class="srclink"' in html
    assert 'title="source 2026-02-27"' in html
    assert 'bcite' not in html


def test_published_pages_use_no_em_dashes():
    latest = three_host_result()
    latest["browsers"] = [{"browser": "Chrome", "engine": "e", "share": 1.0, "kem": "k",
                           "kem_ok": True, "certs": "c", "certs_state": "pilot",
                           "citation_url": "https://x", "citation_date": "2026-01-01"}]
    latest["root_status"] = [{"root_cn": "Some Root", "eta": "2029 (plan)",
                              "citation_url": "https://x", "citation_date": "2026-01-01"}]
    timeline = [{"date": "2026-01-01", "org": "o", "title": "t", "url": "https://x",
                 "summary": "s", "changed": False, "last_reviewed": "2026-12-03"}]
    pages = [render_index(latest),
             render_timeline(timeline, now=date(2026, 12, 3)),
             render_methodology(latest, None)]
    for html in pages:
        assert "\u2014" not in html and "&mdash;" not in html
    # and the real data files that flow onto the pages are em-dash-free too
    for f in ("data/root-status.json", "data/browsers.json", "data/announcements.json",
              "data/roadmap.json"):
        assert "\u2014" not in open(f).read(), f


def test_sitedrop_open_by_default_marks_pqc_handshake_sites():
    latest = three_host_result()
    for r in latest["sites"]:
        r["kem"] = "X25519MLKEM768" if r["domain"] == "ok.example" else "X25519"
        r["pq_kem"] = r["domain"] == "ok.example"
    html = render_index(latest)
    assert '<details class="sitedrop card" open>' in html   # the per-site answer is not hidden
    assert 'class="sitechip pq"' in html          # green PQ-handshake chip
    pq_note = f'{sum(1 for r in latest["sites"] if r.get("pq_kem"))} quantum-safe connections'
    assert pq_note in html
