"""Design-floor checks on the stylesheet: craft rules that regress silently."""

STYLE = open("web/style.css").read()


def test_hover_states_are_gated_to_pointers():
    # touch devices must not get sticky hover; every :hover rule lives inside the gate
    assert "@media (hover: hover)" in STYLE
    start = STYLE.index("@media (hover: hover)")
    end = STYLE.index("\n}", start)          # the gate closes at the first column-0 brace
    gate, outside = STYLE[start:end], STYLE[:start] + STYLE[end:]
    for rule in (".topnav a:hover", "footer a:hover", "tbody tr:hover"):
        assert rule in gate and rule not in outside, rule


def test_selection_is_themed():
    assert "::selection" in STYLE


def test_typography_quality_flags_present():
    assert "text-wrap" in STYLE


def test_dead_and_refused_patterns_removed():
    assert ".callout" not in STYLE          # unused one-sided-bar callout
    assert "8a9099" not in STYLE            # hardcoded low-contrast gray (timeline strength)
    assert "rgba(23,124,67" not in STYLE    # hardcoded table mini-bar tint
    assert "line-clamp" not in STYLE        # hover-only clamped pill text
    assert ".bar-fill" not in STYLE         # empty-at-zero hero bar
    assert "--c1" not in STYLE and "--cother" not in STYLE and ".swatch" not in STYLE
    # the six-color root legend is gone; dots encode PQ state only
    # one status hue: green = PQ. category pills and ETA chips are neutral text
    assert ".alg-rsa" not in STYLE and ".alg-ecdsa" not in STYLE and ".alg-slhdsa" not in STYLE
    assert ".eta-yes" not in STYLE and ".eta-unclear" not in STYLE
    assert ".ok-pill" not in STYLE and ".warn-pill" not in STYLE and ".pilot-pill" not in STYLE
    assert ".certpill" not in STYLE and ".legend" not in STYLE
    assert ".alg" not in STYLE and ".bstack" not in STYLE  # algorithm chips gone from page 1


def test_reduced_motion_still_declared():
    assert "prefers-reduced-motion" in STYLE
