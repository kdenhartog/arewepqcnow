# Night Grid redesign (visual overhaul)

Date: 2026-12-04 · Status: direction approved by Kyle (mockup pick: B).

## Intent

The site reads as generic AI output: cream cards, one radius everywhere, a
decorative hero gradient, system-font stack. Rebuild the visual system so the
page is distinctive and enjoyable to read, using the design direction the user
picked from three built mockups.

## Direction chosen: B, "Night Grid"

Dark observatory: flat near-black page, thin-weight display headline with a
bold "post-quantum", one giant tabular numeral (36/50) with the pinned zero as
the secondary figure, the 50-dot site grid as the hero's centerpiece with
hover-revealed domain names, ledger-style hairline rows for all data. The
light scheme remains via `prefers-color-scheme: light` (a light ledger variant
of the same system).

Approaches considered: A "The Ledger" (light audit-document; recommended by
the agent as the system-safe pick), B "Night Grid" (chosen), C "The Poster"
(Swiss full-bleed field; rejected as unextendable to tables). A and B share a
type system; C was dropped.

## Design decisions (agent's calls, per the delegated "show me your best")

- Type: Sora (variable, display + body) + IBM Plex Mono (data,
  labels, numerals). Sora replaces the mock's Space Grotesk after Impeccable's
  detector flagged Space Grotesk as an overused AI-default face. Self-hosted
  woff2 in `web/fonts/`, `font-display: swap`;
  the site stays zero-request beyond its own files. Replaces the
  system-ui/Roboto default named as a slop tell by three of the reviewed
  skills.
- Color: dark-first tokens, flat backgrounds (no gradients anywhere), status
  hues only where they carry meaning: green = quantum-safe, amber = no public
  plan / stale, red = failure, blue = links. "Unclear" ETAs move from muted
  gray to amber: absence of a plan is a finding, not a footnote.
- Hero: kicker, question headline, one-sentence verdict (new; data-driven for
  the day certificates go non-zero), giant 36, secondary 0/50, dot grid, then
  the daily-recheck line. Sections separated by hairlines instead of
  identical rounded cards; radius only on interactive elements (pills,
  tooltips, sitedrop).
- Motion: the existing single token (160ms, cubic-bezier(0.23,1,0.32,1)) only,
  on press/hover states, behind the pointer gate; no load animations (daily
  utility, Emil's frequency test).
- No new sections; no copy changes beyond the verdict sentence, kicker, and
  footer rewording. Copy rules already enforced by tests (no em dashes) hold.

## Constraints

- No JS, no external requests, WCAG AA contrast, `prefers-reduced-motion`,
  `prefers-color-scheme`, mobile table stacking: all preserved.
- Tests in `tests/test_build.py`, `tests/test_style.py`,
  `tests/test_timeline.py` pin markup contracts (two hero stats, dot-grid
  classes, keydot key line, browser rows, badge classes); the redesign restyles
  rather than removes those structures.
- `build.py` copies `web/fonts/` into `_site/` alongside `style.css`.

## Non-goals

History sparkline (needs a persisted daily series), new "Missing:" section,
FAQ cards, index listing: tracked in `docs/design-improvements.md`, not part
of this visual pass.

## Revision (2026-12-04, user direction)

The methodology page is removed and all routine freshness qualifiers ("as of",
"last updated", "reviewed", stale badges) are dropped from the published
pages. This supersedes improvement #4 (per-row freshness dates) in
docs/design-improvements.md. The audit-failure badge survives: it is an error
notice shown only when a run fails, not a routine freshness stamp.

Same day, second revision: the hero statement is the user's own framing
(quantum-safe connections keep the S in HTTPS; knowing the server is real
takes quantum-safe root certificates) with a meters pointer, chosen over a
distributed variant where the two concepts became the under-number
definitions.

## Detector result

`npx impeccable detect` (static + rendered, via Brave) after the rebuild: one
remaining finding, `[line-length] ~89 chars` on the browser `.bline` rows.
Accepted exception: those are tabular label/status/detail rows, not running
prose; narrowing them would break the single-line ledger layout the table and
browser lists are designed around. Fixed along the way: Space Grotesk swapped
for Sora (flagged overused), light-mode pass green darkened to 4.5:1+, and a
pre-existing favicon filename mismatch (`img/{host}.ico` on disk vs
`img/{host}` in markup) that rendered every source citation as a broken image.
