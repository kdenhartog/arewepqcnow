from datetime import date

from build import render_index, render_methodology, render_timeline
from tests.conftest import three_host_result


def _pq_handshakes(latest):
    return sum(1 for r in latest["sites"] if r.get("pq_kem"))


def test_index_renders_answer_counts_not_a_hero_bar():
    latest = three_host_result()
    html = render_index(latest)
    s = latest["summary"]
    assert "as of" in html.lower()
    assert f'{s["distinct_roots"]} distinct roots' in html
    assert (f'{_pq_handshakes(latest)} of {s["tested"]}</strong> sites completed '
            'a post-quantum TLS handshake') in html
    # the hero bar and giant score are gone: the moving count is prose, not a bar at 0%
    assert 'class="bar"' not in html and 'class="score"' not in html


def test_index_dotgrid_one_dot_per_site_colored_by_root():
    latest = three_host_result()
    html = render_index(latest)
    # one dot per captured site: top root gets c1, unrecognized roots share cother
    assert html.count('class="dot ') == latest["summary"]["tested"]
    assert 'class="dot c1' in html
    assert 'class="dot cother' in html


def test_index_dotgrid_marks_pq_handshakes_solid():
    latest = three_host_result()
    for r in latest["sites"]:
        r["pq_kem"] = r["domain"] == "ok.example"
    html = render_index(latest)
    assert 'class="dot c1 pq"' in html          # solid: PQ handshake
    assert 'class="dot cother"' in html         # hollow: classical only
    assert f'{_pq_handshakes(latest)} PQ handshakes' in html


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
    assert 'data-label="Algorithm"' in html
    assert 'data-label="PQ migration"' in html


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
    assert html.count('class="bcard"') == 2
    assert "Chrome" in html and "Safari" in html
    assert "66%" not in html  # usage shares are not published
    assert "ML-KEM" in html
    assert "engine" in html and "TLS library" in html  # section note names the stacked line
    assert html.count('class="bstack"') == 2
    assert "BoringSSL" in html and "Apple CoreTLS" in html
    assert "https://www.chromium.org/Home/chromium-security/post-quantum-auth-roadmap/" in html
    # full status text is visible; no hover-only clamped pills
    assert "Merkle Tree pilot (CQRP); no PQ X.509 roots" in html
    assert "Hover" not in html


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
    pq_note = f'{sum(1 for r in latest["sites"] if r.get("pq_kem"))} PQ handshakes'
    assert pq_note in html
