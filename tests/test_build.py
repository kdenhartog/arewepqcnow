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
    assert f'{s["distinct_roots"]} distinct root' in html
