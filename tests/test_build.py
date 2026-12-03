from build import render_index
from tests.conftest import three_host_result


def test_index_renders_headline_bar_table_and_statement():
    latest = three_host_result()
    html = render_index(latest)
    s = latest["summary"]
    assert f'{s["pq_anchored"]} / {s["tested"]}' in html          # "0 / 2"
    assert 'class="bar"' in html and "width: 0%" in html
    assert "unverified anchor" in html
    assert "https://crt.sh/?q=" + "a" * 64 in html
    assert "as of" in html.lower()
    assert "no immediate plan" in html                            # Chrome quote, verbatim
    assert f'{s["distinct_roots"]} printers' in html


def test_index_shows_audit_failed_badge_only_on_failure():
    latest = three_host_result()
    assert "audit failed" not in render_index(latest)
    latest["audit_status"] = {"ok": False, "as_of": "2026-12-03T00:00:00+00:00", "tested": 12}
    assert "audit failed on 2026-12-03" in render_index(latest)
