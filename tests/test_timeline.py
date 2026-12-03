import json

from datetime import date

from build import render_timeline, stale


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
    # rendered page must sort entries by date descending, whatever the input order
    html3 = render_timeline(entries, now=date(2026, 12, 3))
    assert html3.index("2026-10-28") < html3.index("2026-02-27")


def test_timeline_roadmap_section_renders_steps_with_citations():
    html = render_timeline(_entries(), now=date(2026, 12, 3))
    assert "Steps in progress" not in html  # absent without roadmap data
    roadmap = [
        {"date": "2024", "org": "o", "status": "done", "title": "PQ key exchange",
         "summary": "s", "url": "https://example.com/x", "citation_date": "2026-06-24"},
        {"date": "2027", "org": "o", "status": "planned", "title": "Root requirements",
         "summary": "s", "url": "https://example.com/y", "citation_date": "2026-02-27"},
    ]
    html2 = render_timeline(_entries(), now=date(2026, 12, 3), roadmap=roadmap)
    assert "Steps in progress" in html2
    assert 'class="mstones"' in html2 and 'class="dot"' in html2
    assert "badge done" in html2 and "badge planned" in html2
    assert "https://example.com/x" in html2 and "https://example.com/y" in html2
