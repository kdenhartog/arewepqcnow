import re
import subprocess

from audit.classify import sig_family
from audit.roots import find_root, normalize_dn, parse_bundle

FIXTURE = "tests/fixtures/roots-sample.pem"


def _blocks():
    pem = open(FIXTURE).read()
    return re.findall(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", pem, re.S)


def _x509(block, *flags):
    out = subprocess.run(["openssl", "x509", "-noout", *flags], input=block.encode(), capture_output=True)
    return out.stdout.decode()


def test_normalize_dn_equates_formats():
    assert normalize_dn("CN = Foo, O = Bar Inc, C = US") == normalize_dn("c=us,o=bar inc,cn = foo")


def test_parse_bundle_three_entries():
    bundle = parse_bundle(open(FIXTURE).read())
    assert len(bundle) == 3
    subj2 = _x509(_blocks()[2], "-subject").removeprefix("subject=")
    entry = bundle[normalize_dn(subj2)]
    assert entry["cn"] and entry["org"]
    assert sig_family(entry["sigalg"]) == "RSA"
    assert entry["not_after"]


def test_find_root_hits_leaf_style_dn_and_misses():
    bundle = parse_bundle(open(FIXTURE).read())
    subj1 = _x509(_blocks()[1], "-subject").removeprefix("subject=").strip()
    leaf_style = re.sub(r"=\s+", "=", subj1)  # how leaf cert issuer lines print
    hit = find_root([leaf_style], bundle)
    assert hit == bundle[normalize_dn(subj1)]
    assert hit["org"]
    assert find_root(["CN=Nope"], bundle) is None


def _ski_of(block):
    out = subprocess.run(["openssl", "x509", "-noout", "-text"], input=block.encode(), capture_output=True)
    m = re.search(r"Subject Key Identifier:\s*\n\s*([0-9A-F:]+)", out.stdout.decode())
    return m.group(1).replace(":", "").lower()


def test_bundle_entries_carry_ski_and_find_root_matches_by_keyid():
    bundle = parse_bundle(open(FIXTURE).read())
    assert all(e.get("ski") for e in bundle.values())
    ski2 = _ski_of(_blocks()[2])
    hit = find_root([], bundle, keyid_candidates=[ski2])
    assert hit == bundle[normalize_dn(_x509(_blocks()[2], "-subject").removeprefix("subject=").strip())]


def _self_signed_p256_pem():
    import tempfile
    key = subprocess.run(["openssl", "ecparam", "-name", "prime256v1", "-genkey"],
                         capture_output=True, check=True).stdout
    with tempfile.NamedTemporaryFile(suffix=".pem") as kf:
        kf.write(key)
        kf.flush()
        out = subprocess.run(
            ["openssl", "req", "-new", "-x509", "-key", kf.name,
             "-subj", "/CN=Test P256 Root/O=Curve Test", "-days", "1"],
            capture_output=True, check=True)
    return out.stdout.decode()


def test_bundle_entries_carry_curve_and_flag_p256():
    # fixture holds two ECDSA P-384 roots and one RSA root: no P-256
    bundle = parse_bundle(open(FIXTURE).read())
    assert {e["curve"] for e in bundle.values()} == {"P-384", None}
    assert not any(e["p256"] for e in bundle.values())
    p256 = parse_bundle(_self_signed_p256_pem())
    entry = next(iter(p256.values()))
    assert entry["curve"] == "P-256" and entry["p256"] is True
