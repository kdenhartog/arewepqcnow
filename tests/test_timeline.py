import json

from datetime import date

from build import render_timeline, stale
from tests.conftest import three_host_result

URLS = [
    "https://blog.google/security/cultivating-a-robust-and-efficient-quantum-safe-https/",
    "https://www.chromium.org/Home/chromium-security/post-quantum-auth-roadmap/",
    "https://googlechrome.github.io/chromerootprogram/cqrp/testing/",
]


def _entries():
    return json.load(open("data/announcements.json"))


def test_stale_flags_old_missing_and_invalid():
    assert stale("2026-01-01", now=date(2026, 12, 3)) is True
    assert stale(None, now=date(2026, 12, 3)) is True
    assert stale("not-a-date", now=date(2026, 12, 3)) is True
    assert stale("2026-12-01", now=date(2026, 12, 3)) is False


def test_timeline_renders_badges_sorted_and_sources():
    entries = _entries()
    old = dict(entries[0], title="Ancient claim", last_reviewed="2026-01-01")
    html = render_timeline(entries + [old], now=date(2026, 12, 3))
    assert "stale" in html
    changed = dict(entries[0], title="Revised claim", changed=True, last_reviewed="2026-12-03")
    html2 = render_timeline(entries + [changed], now=date(2026, 12, 3))
    assert "changed" in html2
    # rendered page must sort entries by date descending, whatever the file order
    html3 = render_timeline(list(reversed(entries)), now=date(2026, 12, 3))
    assert html3.index("2026-10-28") < html3.index("2026-02-27")
    for u in URLS:
        assert u in html2
