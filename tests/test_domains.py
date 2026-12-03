import json

from audit.domains import dedupe_domains, fetch_crux_domains, normalize_origin

FIXTURE = "tests/fixtures/crux-sample.csv.gz"


def test_normalize_origin_strips_port_path_and_idna():
    assert normalize_origin("https://food.gov.uk:8443/path") == "food.gov.uk"
    assert normalize_origin("https://bad") is None
    assert normalize_origin("https://m\u00fcnchen.de/") == "xn--mnchen-3ya.de"


def test_fetch_crux_domains_with_injected_fetch():
    index = [{"name": "2026-10-01.csv.gz"}, {"name": "2026-11-01.csv.gz"}]
    fixture = open(FIXTURE, "rb").read()

    def fake_fetch(url, *args, **kwargs):
        if url.endswith("global"):
            return json.dumps(index).encode()
        return fixture

    domains = fetch_crux_domains(3, fetch=fake_fetch)
    assert domains == ["www.google.com", "youtube.com", "food.gov.uk"]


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
