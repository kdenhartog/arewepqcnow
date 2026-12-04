import json

import audit.run as run_mod
from audit.run import run_audit, write_latest
from tests.conftest import _bundle, _known_issuer_dn, three_host_result


def test_run_audit_summary_and_rows():
    result = three_host_result()
    s = result["summary"]
    assert s["tested"] == 2
    assert s["pq_anchored"] == 0
    assert s["untestable"] == ["dead.example"]
    assert s["unverified_anchors"] == ["mystery.example"]
    assert s["distinct_roots"] == 1
    assert s["top_roots"][0]["sites"] == 1
    assert s["top_roots"][0]["p256"] is True  # fake chain carries a P-256 CA cert
    rows = {r["domain"]: r for r in result["sites"]}
    assert rows["ok.example"]["ct_url"] == "https://crt.sh/?q=" + "a" * 64
    assert rows["ok.example"]["pq"] is False
    assert rows["ok.example"]["ca_p256"] is True
    assert rows["mystery.example"]["ca_p256"] is False
    assert rows["mystery.example"]["unverified"] is True
    assert "Mystery Root" in rows["mystery.example"]["issuer_dn"]
    assert "as_of" in result and result["source"]["name"]


def test_write_latest_fail_soft(tmp_path, monkeypatch):
    result = three_host_result()
    assert result["summary"]["tested"] == 2
    out = tmp_path / "latest.json"
    out.write_text("SENTINEL")
    monkeypatch.setattr(run_mod, "MIN_SUCCESSFUL", 50)
    assert write_latest(result, str(out)) is False
    assert out.read_text() == "SENTINEL"
    monkeypatch.setattr(run_mod, "MIN_SUCCESSFUL", 2)
    assert write_latest(result, str(out)) is True
    assert json.loads(out.read_text())["as_of"]


def test_write_status(tmp_path):
    from audit.run import write_status
    p = tmp_path / "status.json"
    write_status(False, 12, str(p))
    d = json.loads(p.read_text())
    assert d["ok"] is False and d["tested"] == 12 and d["as_of"]


def test_main_applies_ownership_dedupe(tmp_path, monkeypatch):
    def hit(host):
        return {"host": host, "status": "ok", "chain_len": 3,
                "leaf_sha256": "c" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn()}
    hosts = ["www.a.com", "www.b.com", "c.com"]
    monkeypatch.setattr(run_mod, "fetch_majestic_top", lambda limit: hosts)
    monkeypatch.setattr(run_mod, "capture_chain", lambda host, timeout=12.0: hit(host))
    own = tmp_path / "own.json"
    own.write_text(json.dumps([{"match": "www\\.b\\.com|c\\.com", "org": "Same"}]))
    out = tmp_path / "latest.json"
    rc = run_mod.main(["--limit", "140", "--out", str(out), "--ownership", str(own),
                       "--bundle-cache", "tests/fixtures/roots-sample.pem", "--sample", str(tmp_path / "missing-sample.json"),
                       "--status-out", str(tmp_path / "status.json"), "--radar-sample", str(tmp_path / "missing-radar.json")])
    assert rc == 0
    assert json.loads(out.read_text())["summary"]["tested"] == 2  # b and c share org "Same"


def test_main_writes_failure_status_when_fetch_blows_up(tmp_path, monkeypatch):
    def boom(limit):
        raise RuntimeError("403 rate limited")
    monkeypatch.setattr(run_mod, "fetch_majestic_top", boom)
    out = tmp_path / "latest.json"
    out.write_text("PREVIOUS-GOOD")
    st = tmp_path / "status.json"
    rc = run_mod.main(["--out", str(out), "--ownership", "data/ownership.json",
                       "--bundle-cache", "tests/fixtures/roots-sample.pem", "--status-out", str(st),
                       "--sample", str(tmp_path / "missing-sample.json"), "--radar-sample", str(tmp_path / "missing-radar.json")])
    assert rc == 1
    assert out.read_text() == "PREVIOUS-GOOD"
    assert json.loads(st.read_text())["ok"] is False


def test_main_excludes_adult_domains(tmp_path, monkeypatch):
    def hit(host):
        return {"host": host, "status": "ok", "chain_len": 3,
                "leaf_sha256": "d" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn()}
    hosts = ["www.a.com", "www.xvideos.com", "www.b.com"]
    monkeypatch.setattr(run_mod, "fetch_majestic_top", lambda limit: hosts)
    monkeypatch.setattr(run_mod, "capture_chain", lambda host, timeout=12.0: hit(host))
    own = tmp_path / "own.json"
    own.write_text(json.dumps([{"match": "xvideos", "org": "(adult)"}]))
    out = tmp_path / "latest.json"
    rc = run_mod.main(["--out", str(out), "--ownership", str(own),
                       "--bundle-cache", "tests/fixtures/roots-sample.pem", "--sample", str(tmp_path / "missing-sample.json"),
                       "--status-out", str(tmp_path / "status.json"), "--radar-sample", str(tmp_path / "missing-radar.json")])
    assert rc == 0
    sites = [r["domain"] for r in json.loads(out.read_text())["sites"]]
    assert sites == ["www.a.com", "www.b.com"]


def test_main_publishes_when_capture_ratio_is_healthy(tmp_path, monkeypatch):
    def hit(host):
        return {"host": host, "status": "ok", "chain_len": 3,
                "leaf_sha256": "e" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn()}
    hosts = [f"site{i}.example" for i in range(40)]
    monkeypatch.setattr(run_mod, "fetch_majestic_top", lambda limit: hosts)
    monkeypatch.setattr(run_mod, "capture_chain",
                        lambda host, timeout=12.0: hit(host) if host not in {"site0", "site1", "site2", "site3", "site4"} else {"host": host, "status": "error"})
    own = tmp_path / "own.json"
    own.write_text(json.dumps([]))
    out = tmp_path / "latest.json"
    rc = run_mod.main(["--out", str(out), "--ownership", str(own),
                       "--bundle-cache", "tests/fixtures/roots-sample.pem", "--sample", str(tmp_path / "missing-sample.json"),
                       "--status-out", str(tmp_path / "status.json"), "--radar-sample", str(tmp_path / "missing-radar.json")])
    assert rc == 0  # 35 of 40 captured (87.5%) clears the 80% floor


def test_anchor_walk_matches_browser_behavior(tmp_path, monkeypatch):
    # forms.gle-style: served chain ends at a cross-cert issued by a legacy root
    # that is NOT in the bundle; the browser's real anchor is GTS Root R1 (in
    # bundle), reachable because WR3's AKI equals GTS Root R1's SKI.
    def capture_fn(host, timeout=12.0):
        return {"host": host, "status": "ok", "chain_len": 3,
                "leaf_sha256": "f" * 64,
                "leaf_issuer_dn": "C = US, O = Google Trust Services, CN = WR3",
                "leaf_aki": None,
                "last_subject_dn": "C = US, O = Google Trust Services, CN = GTS Root R1",
                "last_issuer_dn": "C = BE, O = GlobalSign nv-sa, OU = Root CA, CN = GlobalSign Root CA",
                "certs": [{"subject": "CN = WR3, O = Google Trust Services", "aki": "cbd0bda9e1980551a14d37a28379ce8d1d2ae484"},
                          {"subject": "C = US, O = Google Trust Services, CN = GTS Root R1", "aki": None}]}
    result = run_audit(["forms-gle-style.example"], ownership=[],
                       bundle=_bundle(), capture_fn=capture_fn)
    row = result["sites"][0]
    assert row["root_cn"] == "DigiCert Assured ID Root G3"
    assert not row.get("unverified")


def test_main_truncates_sample_to_fifty_sites(tmp_path, monkeypatch):
    def hit(host):
        return {"host": host, "status": "ok", "chain_len": 3,
                "leaf_sha256": "a" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn()}
    hosts = [f"site{i}.example" for i in range(60)]
    monkeypatch.setattr(run_mod, "fetch_majestic_top", lambda limit: hosts)
    monkeypatch.setattr(run_mod, "capture_chain", lambda host, timeout=12.0: hit(host))
    own = tmp_path / "own.json"
    own.write_text(json.dumps([]))
    monkeypatch.setattr(run_mod, "MIN_SUCCESSFUL", 50)
    out = tmp_path / "latest.json"
    rc = run_mod.main(["--out", str(out), "--ownership", str(own),
                       "--bundle-cache", "tests/fixtures/roots-sample.pem", "--sample", str(tmp_path / "missing-sample.json"),
                       "--status-out", str(tmp_path / "status.json"), "--radar-sample", str(tmp_path / "missing-radar.json")])
    assert rc == 0
    d = json.loads(out.read_text())
    assert d["summary"]["tested"] == 50                       # the published sample is exactly 50
    assert [r["domain"] for r in d["sites"]][0] == "site0.example"


def test_main_prefers_fresh_committed_sample(tmp_path, monkeypatch):
    import datetime
    sample = {"source": "SimilarWeb Top Websites (global)", "source_url": "https://www.similarweb.com/top-websites/",
              "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
              "domains": ["www.a.com", "www.b.com"]}
    (tmp_path / "sample.json").write_text(json.dumps(sample))
    def hit(host):
        return {"host": host, "status": "ok", "chain_len": 3,
                "leaf_sha256": "b" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn(),
                "certs": [{"subject": "C = US, O = The Go Daddy Group, Inc., OU = Go Daddy Class 2 Certification Authority",
                           "aki": None}]}
    monkeypatch.setattr(run_mod, "capture_chain", lambda host, timeout=12.0: hit(host))
    monkeypatch.setattr(run_mod, "fetch_majestic_top", lambda limit: [])
    monkeypatch.setattr(run_mod, "MIN_SUCCESSFUL", 2)
    own = tmp_path / "own.json"
    own.write_text(json.dumps([]))
    out = tmp_path / "latest.json"
    rc = run_mod.main(["--sample", str(tmp_path / "sample.json"), "--out", str(out),
                       "--radar-sample", str(tmp_path / "missing-radar.json"),
                       "--ownership", str(own), "--bundle-cache", "tests/fixtures/roots-sample.pem",
                       "--status-out", str(tmp_path / "status.json")])
    assert rc == 0
    d = json.loads(out.read_text())
    assert [r["domain"] for r in d["sites"]] == ["www.a.com", "www.b.com"]
    assert d["source"]["name"].startswith("SimilarWeb")


def test_stale_sample_falls_back_to_majestic(tmp_path, monkeypatch):
    import datetime
    old = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=30)
    sample = {"source": "SimilarWeb", "fetched_at": old.isoformat(), "domains": ["stale.example"]}
    (tmp_path / "sample.json").write_text(json.dumps(sample))
    def hit(host):
        return {"host": host, "status": "ok", "chain_len": 3,
                "leaf_sha256": "c" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn()}
    seen = []
    monkeypatch.setattr(run_mod, "fetch_majestic_top", lambda limit: seen.append(1) or ["fresh.example"])
    monkeypatch.setattr(run_mod, "capture_chain", lambda host, timeout=12.0: hit(host))
    monkeypatch.setattr(run_mod, "MIN_SUCCESSFUL", 1)
    own = tmp_path / "own.json"
    own.write_text(json.dumps([]))
    out = tmp_path / "latest.json"
    rc = run_mod.main(["--sample", str(tmp_path / "sample.json"), "--out", str(out),
                       "--ownership", str(own), "--bundle-cache", "tests/fixtures/roots-sample.pem",
                       "--status-out", str(tmp_path / "status.json"), "--radar-sample", str(tmp_path / "missing-radar.json")])
    assert rc == 0
    assert json.loads(out.read_text())["source"]["name"].startswith("Majestic")
    assert seen


def test_radar_sample_constrained_by_majestic_order(tmp_path, monkeypatch):
    # Radar gives the (unordered) top-500 SET; Majestic supplies the ordering.
    # Sites outside the Radar set are excluded even if Majestic ranks them high.
    def hit(host):
        return {"host": host, "status": "ok", "chain_len": 3,
                "leaf_sha256": "a" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn()}
    monkeypatch.setattr(run_mod, "fetch_majestic_top",
                        lambda limit: ["outside.example", "c.example", "a.example", "b.example"] + [f"more{i}.example" for i in range(60)])
    monkeypatch.setattr(run_mod, "capture_chain", lambda host, timeout=12.0: hit(host))
    own = tmp_path / "own.json"
    own.write_text(json.dumps([]))
    monkeypatch.setattr(run_mod, "MIN_SUCCESSFUL", 3)
    out = tmp_path / "latest.json"
    rc = run_mod.main(["--radar-sample", "tests/fixtures/sample-radar.json",
                       "--sample", str(tmp_path / "missing.json"),
                       "--out", str(out), "--ownership", str(own),
                       "--bundle-cache", "tests/fixtures/roots-sample.pem",
                       "--status-out", str(tmp_path / "status.json")])
    assert rc == 0
    d = json.loads(out.read_text())
    got = [r["domain"] for r in d["sites"]]
    assert "outside.example" not in got          # not in Radar set -> excluded
    assert got == ["c.example", "a.example", "b.example"]  # majestic order preserved
    assert d["source"]["name"].startswith("Cloudflare Radar")


def test_build_sample_seeds_from_similarweb_fills_from_radar():
    sw = ["brave.example"]                                   # SimilarWeb order
    radar = ["filler1.example", "filler2.example", "brave.example"]  # unordered set
    majestic = ["filler1.example", "filler2.example", "brave.example"]  # order source
    domains, sources = run_mod.build_sample(sw, radar, majestic, ownership=[])
    assert domains == ["brave.example", "filler1.example", "filler2.example"]
    assert any("SimilarWeb" in s for s in sources) and any("Radar" in s for s in sources)


def test_build_sample_dedupes_fill_and_respects_exclusions():
    sw = ["google.com"]
    radar = ["youtube.com", "www.google.com", "nginx.org", "nginx.com"]
    majestic = ["youtube.com", "nginx.org", "nginx.com"]
    domains, _ = run_mod.build_sample(sw, radar, majestic,
                                      ownership=[("goog|youtube", "Google")],
                                      sample_size=3)
    # youtube excluded as adult? no — as same-org Google; www.google.com brand dupe; nginx.com brand dupe
    assert domains == ["google.com", "nginx.org"]


def test_run_audit_retries_transient_capture_failures():
    calls = {"flaky.example": 0}

    def flaky(host, timeout=12.0):
        if host == "flaky.example":
            calls["flaky.example"] += 1
            if calls["flaky.example"] == 1:
                return {"host": host, "status": "error"}
            return {"host": host, "status": "ok", "chain_len": 3,
                    "leaf_sha256": "a" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                    "leaf_aki": None, "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn()}
        return {"host": host, "status": "ok", "chain_len": 3,
                "leaf_sha256": "b" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                "leaf_aki": None, "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn()}

    result = run_audit(["flaky.example", "steady.example"], ownership=[],
                       bundle=_bundle(), capture_fn=flaky)
    assert calls["flaky.example"] == 2          # retried exactly once
    assert result["summary"]["tested"] == 2
    assert result["summary"]["untestable"] == []
