import re

from audit.capture import parse_chain

FIXTURE = "tests/fixtures/s_client_output.txt"


def test_parse_chain_extracts_leaf_and_chain():
    raw = open(FIXTURE).read()
    c = parse_chain(raw)
    assert c["chain_len"] >= 2
    assert len(c["leaf_sha256"]) == 64
    assert c["leaf_sha256"] == c["leaf_sha256"].lower() and ":" not in c["leaf_sha256"]
    assert c["leaf_issuer_dn"]
    assert c["last_issuer_dn"] is not None


def test_parse_chain_empty_returns_none():
    assert parse_chain("") is None
    assert parse_chain("no certs here") is None


def test_parse_chain_extracts_leaf_authority_keyid():
    c = parse_chain(open(FIXTURE).read())
    assert c["leaf_aki"] and re.fullmatch(r"[0-9a-f]{40}", c["leaf_aki"])


def test_parse_chain_extracts_negotiated_kem_group():
    c = parse_chain(open(FIXTURE).read())
    assert c["kem"] == "X25519MLKEM768"


def test_parse_chain_kem_none_when_missing():
    raw = "\n".join(ln for ln in open(FIXTURE).read().splitlines()
                    if "Negotiated TLS1.3 group" not in ln)
    assert parse_chain(raw)["kem"] is None
