import re

from audit.domains import load_ownership, org_for

MAP = load_ownership("data/ownership.json")


def test_every_pattern_compiles():
    for pattern, org in MAP:
        assert re.compile(pattern), pattern


def test_dotted_domains_match_after_unescaping():
    checks = {"www.apple.com": "Apple", "icloud.com": "Apple", "vk.com": "VK",
              "chatgpt.com": "OpenAI", "www.reddit.com": "Reddit"}
    for domain, expected in checks.items():
        assert org_for(domain, MAP) == expected, domain


def test_shorteners_map_to_parent_orgs_without_false_positives():
    checks = {"youtu.be": "Google", "goo.gl": "Google", "wa.me": "Meta",
              "x.com": "X", "t.co": "X", "twitter.com": "X"}
    for domain, expected in checks.items():
        assert org_for(domain, MAP) == expected, domain
    assert org_for("wix.com", MAP) != "X"      # anchored X pattern must not catch wix
    assert org_for("tumblr.com", MAP) is None  # no accidental substring hits
