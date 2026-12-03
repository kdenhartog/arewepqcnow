import json

from audit.domains import dedupe_domains, drop_orgs, fetch_majestic_top, normalize_origin

FIXTURE = "tests/fixtures/crux-sample.csv.gz"


def test_normalize_origin_strips_port_path_and_idna():
    assert normalize_origin("https://food.gov.uk:8443/path") == "food.gov.uk"
    assert normalize_origin("https://bad") is None
    assert normalize_origin("https://m\u00fcnchen.de/") == "xn--mnchen-3ya.de"


def test_fetch_majestic_top_keeps_file_rank_order_and_normalizes():
    fixture = open("tests/fixtures/majestic-sample.csv", "rb").read()
    domains = fetch_majestic_top(4, fetch=lambda url, *a, **k: fixture)
    # bad-line skipped, IDNA applied, file order (rank) preserved
    assert domains == ["google.com", "youtube.com", "third-site.org", "xn--mnchen-3ya.de"]


def test_dedupe_keeps_first_site_of_each_org():
    ownership = [("goog|youtube", "Google"), ("amazon", "Amazon")]
    assert dedupe_domains(["www.google.com", "youtube.com", "www.amazon.de"], ownership) == [
        "www.google.com",
        "www.amazon.de",
    ]


def test_load_ownership_reads_json_map(tmp_path):
    from audit.domains import load_ownership
    p = tmp_path / "ownership.json"
    p.write_text(json.dumps([{"match": "goog|youtube", "org": "Google"}]))
    assert load_ownership(str(p)) == [("goog|youtube", "Google")]


def test_http_get_retries_transient_failures(tmp_path, monkeypatch):
    import urllib.error
    from audit import domains as dm
    calls = {"n": 0}
    class R:
        def read(self):
            return b"ok"
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
    def flaky_urllib(req, timeout=None):
        calls["n"] += 1
        if calls["n"] < 3:
            raise urllib.error.URLError("HTTP Error 403: Forbidden")
        return R()
    monkeypatch.setattr(dm.urllib.request, "urlopen", flaky_urllib)
    monkeypatch.setattr(dm.time, "sleep", lambda s: None)
    assert dm.http_get("https://example.com") == b"ok"
    assert calls["n"] == 3


def test_drop_orgs_removes_excluded_categories():
    ownership = [("xvideos|pornhub", "(adult)"), ("amazon", "Amazon")]
    domains = ["www.xvideos.com", "www.amazon.com", "www.pornhub.com", "youtube.com"]
    assert drop_orgs(domains, ownership, {"(adult)"}) == ["www.amazon.com", "youtube.com"]


def test_dedupe_collapses_same_brand_across_tlds():
    domains = ["nginx.org", "nginx.com", "bbc.co.uk", "bbc.com", "example.net"]
    assert dedupe_domains(domains, []) == ["nginx.org", "bbc.co.uk", "example.net"]


def test_dedupe_brand_rule_plays_fine_with_ownership_rule():
    domains = ["google.com", "goo.gl", "nginx.org", "nginx.com"]
    ownership = [("goog|youtube|goo\\.gl", "Google")]  # covers google.com AND goo.gl, like the real map
    assert dedupe_domains(domains, ownership) == ["google.com", "nginx.org"]
