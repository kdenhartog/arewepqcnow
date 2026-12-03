from build import render_index
from tests.conftest import three_host_result


def test_index_renders_headline_bar_table_and_statement():
    latest = three_host_result()
    html = render_index(latest)
    s = latest["summary"]
    assert f'{s["pq_anchored"]} / {s["tested"]}' in html          # "0 / 2"
    assert 'class="bar"' in html and "width: 0%" in html
    assert "as of" in html.lower()
    assert f'{s["distinct_roots"]} roots' in html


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


def test_index_renders_concentration_and_survives_empty_top_roots():
    latest = three_host_result()
    s = latest["summary"]
    top = s["top_roots"][0]
    html = render_index(latest)
    assert f'{s["distinct_roots"]} roots' in html
    assert f"top: {top['cn']}" in html
    latest["summary"]["top_roots"] = []
    html2 = render_index(latest)  # must not raise IndexError
    assert f'{s["distinct_roots"]} roots' in html2


def test_index_omits_ct_link_when_fingerprint_missing():
    latest = three_host_result()
    for r in latest["sites"]:
        if r["domain"] == "ok.example":
            r["ct_url"] = None
    html = render_index(latest)
    assert "crt.sh/?q=None" not in html


def test_root_table_rows_counts_eta_and_unclear():
    latest = three_host_result()
    s = latest["summary"]
    latest["root_status"] = [
        {"root_cn": s["top_roots"][0]["cn"], "eta": "2029 — plan", "last_reviewed": "2026-12-03",
         "citation_url": "https://example.com/digicert-plan", "citation_date": "2026-05-28"},
    ]
    html = render_index(latest)
    # one row per distinct root
    assert html.count('<td class="root-name">') == s["distinct_roots"]
    # per-root reliance counts (numbers) render
    for t in s["top_roots"]:
        assert f'<td class="count">{t["sites"]}</td>' in html
    # cited ETA renders with link; roots without an entry render "Unclear"
    assert "https://example.com/digicert-plan" in html
    assert "Unclear" in html
    # PQ column: classical algorithms get the red mark in every row
    assert html.count("✗ classical") >= s["distinct_roots"]
