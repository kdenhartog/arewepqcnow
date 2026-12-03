import json

import audit.run as run_mod
from audit.run import run_audit, write_latest
from tests.conftest import _known_issuer_dn, three_host_result


def test_run_audit_summary_and_rows():
    result = three_host_result()
    s = result["summary"]
    assert s["tested"] == 2
    assert s["pq_anchored"] == 0
    assert s["untestable"] == ["dead.example"]
    assert s["unverified_anchors"] == ["mystery.example"]
    assert s["distinct_roots"] == 1
    assert s["top_roots"][0]["sites"] == 1
    rows = {r["domain"]: r for r in result["sites"]}
    assert rows["ok.example"]["ct_url"] == "https://crt.sh/?q=" + "a" * 64
    assert rows["ok.example"]["pq"] is False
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
    monkeypatch.setattr(run_mod, "fetch_crux_domains", lambda limit: hosts)
    monkeypatch.setattr(run_mod, "capture_chain", lambda host, timeout=12.0: hit(host))
    own = tmp_path / "own.json"
    own.write_text(json.dumps([{"match": "www\\.b\\.com|c\\.com", "org": "Same"}]))
    monkeypatch.setattr(run_mod, "MIN_SUCCESSFUL", 2)
    out = tmp_path / "latest.json"
    rc = run_mod.main(["--limit", "140", "--out", str(out), "--ownership", str(own),
                       "--bundle-cache", "tests/fixtures/roots-sample.pem",
                       "--status-out", str(tmp_path / "status.json")])
    assert rc == 0
    assert json.loads(out.read_text())["summary"]["tested"] == 2  # b and c share org "Same"


def test_main_writes_failure_status_when_fetch_blows_up(tmp_path, monkeypatch):
    def boom(limit):
        raise RuntimeError("403 rate limited")
    monkeypatch.setattr(run_mod, "fetch_crux_domains", boom)
    out = tmp_path / "latest.json"
    out.write_text("PREVIOUS-GOOD")
    st = tmp_path / "status.json"
    rc = run_mod.main(["--out", str(out), "--ownership", "data/ownership.json",
                       "--bundle-cache", "tests/fixtures/roots-sample.pem", "--status-out", str(st)])
    assert rc == 1
    assert out.read_text() == "PREVIOUS-GOOD"
    assert json.loads(st.read_text())["ok"] is False
