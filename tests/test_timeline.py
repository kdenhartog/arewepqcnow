import json

from build import render_timeline


def test_timeline_sorts_entries_by_date_desc():
    entries = json.load(open("data/announcements.json"))
    html = render_timeline(entries)
    assert html.index("2026-10-28") < html.index("2026-02-27")
