from build import render_index
from tests.conftest import three_host_result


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
    render_index(latest)
    latest["summary"]["top_roots"] = []
    html = render_index(latest)  # must not raise on missing rank data
    assert "</html>" in html
