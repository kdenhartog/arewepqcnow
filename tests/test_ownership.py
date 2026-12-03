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
