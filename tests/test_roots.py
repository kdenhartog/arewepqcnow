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
