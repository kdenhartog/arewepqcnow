import json

import audit.run as run_mod
from audit.classify import is_pq_signature
from audit.roots import parse_bundle
from audit.run import run_audit, write_latest

KNOWN = None  # resolved from fixture in fixture_scope helper


def _bundle():
    return parse_bundle(open("tests/fixtures/roots-sample.pem").read())


def _known_issuer_dn():
    import re, subprocess
    pem = open("tests/fixtures/roots-sample.pem").read()
    blocks = re.findall(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", pem, re.S)
    out = subprocess.run(["openssl", "x509", "-noout", "-subject"], input=blocks[1].encode(), capture_output=True)
    return out.stdout.decode().strip().removeprefix("subject=")


def _fake_captures():
    def capture_fn(host, timeout=12.0):
        if host == "ok.example":
            return {"host": host, "status": "ok", "chain_len": 3,
                    "leaf_sha256": "a" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                    "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn()}
        if host == "mystery.example":
            return {"host": host, "status": "ok", "chain_len": 2,
                    "leaf_sha256": "b" * 64, "leaf_issuer_dn": "CN = Mystery Root, O = Unknown Org",
                    "last_subject_dn": "CN = Mid2", "last_issuer_dn": "CN = Mystery Root, O = Unknown Org"}
        return {"host": host, "status": "error"}
    return capture_fn


def test_run_audit_summary_and_rows():
    result = run_audit(["ok.example", "mystery.example", "dead.example"],
                       ownership=[], bundle=_bundle(), capture_fn=_fake_captures())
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
    result = run_audit(["ok.example", "mystery.example", "dead.example"],
                       ownership=[], bundle=_bundle(), capture_fn=_fake_captures())
    assert result["summary"]["tested"] == 2
    out = tmp_path / "latest.json"
    out.write_text("SENTINEL")
    monkeypatch.setattr(run_mod, "MIN_SUCCESSFUL", 50)
    assert write_latest(result, str(out)) is False
    assert out.read_text() == "SENTINEL"
    monkeypatch.setattr(run_mod, "MIN_SUCCESSFUL", 2)
    assert write_latest(result, str(out)) is True
    assert json.loads(out.read_text())["as_of"]
