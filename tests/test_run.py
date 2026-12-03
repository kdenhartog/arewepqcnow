import json

import audit.run as run_mod
from audit.run import run_audit, write_latest
from tests.conftest import three_host_result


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
