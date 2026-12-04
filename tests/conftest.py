import re
import subprocess

import pytest

from audit.roots import parse_bundle
from audit.run import run_audit


def _bundle():
    return parse_bundle(open("tests/fixtures/roots-sample.pem").read())


def _known_issuer_dn():
    pem = open("tests/fixtures/roots-sample.pem").read()
    blocks = re.findall(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", pem, re.S)
    out = subprocess.run(["openssl", "x509", "-noout", "-subject"], input=blocks[1].encode(), capture_output=True)
    return out.stdout.decode().strip().removeprefix("subject=")


def fake_captures():
    def capture_fn(host, timeout=12.0):
        if host == "ok.example":
            return {"host": host, "status": "ok", "chain_len": 3,
                    "leaf_sha256": "a" * 64, "leaf_issuer_dn": _known_issuer_dn(),
                    "last_subject_dn": "CN = Mid", "last_issuer_dn": _known_issuer_dn(),
                    "certs": [
                        {"subject": None, "aki": None, "curve": "P-384"},
                        {"subject": None, "aki": None, "curve": "P-256"},
                    ]}
        if host == "mystery.example":
            return {"host": host, "status": "ok", "chain_len": 2,
                    "leaf_sha256": "b" * 64, "leaf_issuer_dn": "CN = Mystery Root, O = Unknown Org",
                    "last_subject_dn": "CN = Mid2", "last_issuer_dn": "CN = Mystery Root, O = Unknown Org"}
        return {"host": host, "status": "error"}
    return capture_fn


def three_host_result():
    return run_audit(["ok.example", "mystery.example", "dead.example"],
                     ownership=[], bundle=_bundle(), capture_fn=fake_captures())
