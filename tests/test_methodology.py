import re

from build import render_methodology

CHROME_QUOTE = "no immediate plan to add traditional X.509 certificates containing post-quantum cryptography to the Chrome Root Store"

URLS = [
    "https://blog.google/security/cultivating-a-robust-and-efficient-quantum-safe-https/",
    "https://www.chromium.org/Home/chromium-security/post-quantum-auth-roadmap/",
    "https://googlechrome.github.io/chromerootprogram/cqrp/testing/",
    "https://curl.se/ca/cacert.pem",
]

FACTS = [
    "verifies by default",            # default-path rule
    "excluded from the denominator",  # untestable rule
    "Tranco" if False else "CrUX",    # domain list source
    "unverified anchor",              # unknown-DN handling
    "audit failed",                   # failure badge behavior
]


def test_methodology_contains_quote_sources_and_semantics():
    html = re.sub(r"\s+", " ", render_methodology())  # rendered text collapses newlines
    assert CHROME_QUOTE in html
    for u in URLS:
        assert u in html
    for fact in FACTS:
        assert fact in html
