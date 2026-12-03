# Design review: 10 improvements from the "are we yet" family

Date: 2026-12-04 · Method: Brave Search (`bx`) for the family, fetched and read
10 live member sites, plus the Tridimensi review of AI web-design skills
([tridimensi.pro](https://tridimensi.pro/blog/best-ai-skills-for-web-design/)).
Each skill's actual source (SKILL.md / README) was pulled from its repo and its
concrete rules extracted — not just the article's summary. This site ("Are We
Using Post Quantum Crypto Now?") is itself an are-we-yet site, so the family is
the right reference class.

## The 10 sites reviewed

| Site | Subject | Signature design move worth copying |
| --- | --- | --- |
| [arewefastyet.com](https://arewefastyet.com/) | SpiderMonkey perf (the 2013 original) | Time-range selector, per-benchmark deep links, "Open an issue" in footer |
| [arewefastyet.pages.dev](https://arewefastyet.pages.dev/) | rustc compile speed | Stated reading direction ("Lower is better"), FAQ link, benchmark selector |
| [arewegameyet.rs](https://arewegameyet.rs/) | Rust gamedev | Category cards with live crate counts; honest "ecosystem is still very young" intro |
| [arewewebyet.org](https://www.arewewebyet.org/) | Rust web | Prose verdict in the h1 ("Yes! And it's freaking fast!"), 7-level maturity legend, FAQ-phrased headings |
| [arewelearningyet.com](https://www.arewelearningyet.com/) | Rust ML | Two-line verdict ("Yes, for inference… Not yet for training at scale"), graded category shelves, every claim dated, dead entries labeled not dropped |
| [areweasyncyet.rs](https://areweasyncyet.rs/) | Rust async/await | One blocker per bullet, each with the stabilizing version + RFC/issue links |
| [areweideyet.com](https://areweideyet.com/) | Rust IDE support | ✓ vs ✓¹ feature matrix; a per-entry date on every editor |
| [areweguiyet.com](https://www.areweguiyet.com/) | Rust GUI | Prose verdict ("The roots aren't deep but the seeds are planted"), tag filters, live crates.io badges |
| [arewewaylandyet.com](https://arewewaylandyet.com/) | Wayland | Terse verdict ("Mostly...") and a named **Missing:** section |
| [bgrins.github.io/areweyet/](https://bgrins.github.io/areweyet/) | The Mozilla template ancestor | Burnup chart; the family is indexed at [wiki.mozilla.org/Areweyet](https://wiki.mozilla.org/Areweyet) |

Two more fetches failed instructively: `arewesliceyet.com` is NXDOMAIN and
`areweaudioyet.com` was hijacked into spam. The genre rots; see #10.

## The nine skills, concretely

The article names nine skills; these are the rules extracted from their
sources that govern the improvements below.

| Skill | Source | Concrete rules adopted here |
| --- | --- | --- |
| frontend-design | [anthropics/skills](https://github.com/anthropics/skills/tree/main/skills/frontend-design) | "A big number with a small label, supporting stats, and a gradient accent is the default treatment." Tells to avoid: ALL-CAPS labels, single-accent-word headlines, middle-dot meta strings (`A · B · C`), one border-radius on everything regardless of hierarchy, the same soft shadow under each card, numbered markers on non-sequences. Line length < 80 chars; 1–2 clearly distinct typefaces; spend boldness in one place. |
| Impeccable | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | 62 deterministic slop-detector rules (the article's 59 has since grown) and 24 commands (article said 23). Runs with no LLM: `npx impeccable detect _site/` scans this site's plain HTML; exit 2 = findings, `--list-rules` prints every rule. `critique` = scored UX review, `audit` = P0–P3 findings. |
| UI/UX Pro Max | [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Priority table: contrast 4.5:1, touch targets 44×44px with 8px spacing, no hover-only affordances, no 0ms state changes, base 16px / line-height 1.5, no gray-on-gray, semantic tokens not raw hex, one duration per transition is an anti-pattern, never rely on color alone in charts. |
| web-design-engineer | [ConardLi/garden-skills](https://github.com/ConardLi/garden-skills/blob/main/skills/web-design-engineer/SKILL.md) | Cliché table: `Inter / Roboto / Arial / Fraunces / system-ui` as display "reads as demo page"; purple→pink→blue gradients; rounded card + colored left border; emoji as icons; **fabricated stats = never**. Critique thresholds: font families ≤ 2, controlled color count ≤ 4, title/body ratio ≥ 2.5×, 8pt spacing grid, "if I delete this, does the design get worse?". |
| emil-design-eng | [emilkowalski/skills](https://github.com/emilkowalski/skills/blob/main/skills/emil-design-eng/SKILL.md) | Frequency test (100+ uses/day = no animation, ever); purpose required; ease-out for enter/exit, `ease` for hover/color, linear for constant motion, never ease-in for UI; `--ease-out: cubic-bezier(0.23, 1, 0.32, 1)`; durations: press 100–160ms, tooltips 125–200ms, UI < 300ms; `:active` scale 0.95–0.98; never animate from `scale(0)`; exact properties, never `transition: all`. |
| taste-skill (`design-taste-frontend`) | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | One design system per page, equal left/right edges; real photographs and real icons, not SVG stand-ins; effects only where the subject earns them — "cafe, hotel, shop, studio and services get only photo- and type-led moments"; audit an existing page in a real browser before changing anything; checker at 1440/1024/820/768/390. |
| designer-skills | [julianoczkowski/designer-skills](https://github.com/julianoczkowski/designer-skills) | 8-phase flow (grill-me → design-brief → information-architecture → design-tokens → frontend-design → design-review) with decisions persisted to `.design/`; 8 named aesthetic philosophies with concrete parameters; mobile-first at 375px; dark mode by default; respect-existing-code checklist before generating anything. |
| tastemaker | [codeswithroh/tastemaker](https://github.com/codeswithroh/tastemaker/blob/main/skills/tastemaker/SKILL.md) | Contrast is a contract, not a check: text-safe ≥ 4.5:1, UI-safe ≥ 3.0:1, every pairing enumerated. `audit_motion.py` fails `transition: all`, ease-in on UI, `scale(0)`, layout-property animation, hover without pointer gating, UI motion > 300ms unstated. **Em dash ban in all shipped copy.** Spacing rule: a card's internal padding ≤ the gap between cards; content cards ≥ 24px internal. Hero → 3 cards → CTA → footer is the top page-level slop tell. |
| landing-page-design | [elayadesign/ai-design-skills](https://github.com/elayadesign/ai-design-skills/blob/main/skills/landing-page-design/SKILL.md) | "Never use gradients in backgrounds. Backgrounds are flat." Fonts: Geist, Manrope, Geist Mono, Poppins; **never** Inter, Roboto, Arial, Open Sans, Helvetica; no italics; one typeface per site (mono allowed for numeric/data UI); cap at semibold; no orphaned words (`text-wrap: balance/pretty`); copy must be specific ("Cut your weekly reporting from 4 hours to 15 minutes"), never "streamline/optimize". |

## What already holds up here (do not "improve" these)

- No JS, dark mode, `prefers-reduced-motion`, focus-visible, `hover:hover` pointer gate.
- Per-claim source icons with dated tooltips; every ETA cites its organization.
- The honest zero (0/50 certificates) with the explanation of why it stays 0.
- Numbers first, one dot per site with a key; `text-wrap: balance/pretty` already applied.
- The motion token `160ms cubic-bezier(0.23,1,0.32,1)` is, verbatim, Emil's `--ease-out` — the site accidentally implements the skill's button recipe correctly (pills scale 0.97 on `:active`).

## The 10 improvements

Each names: the family pattern that proves it, the skill rules that govern it,
and the concrete change in this repo.

### 1. Answer the title in a sentence, right under the h1
Every strong member answers in prose at the top: arewewebyet ("Yes! And it's
freaking fast!"), arewewaylandyet ("Mostly..."), arewelearningyet's two-line
verdict. Here the h1 asks the question and only the two big numbers hint at
the answer; `.why` reads as a footnote below the stat block.
**Change** (`web/templates.py`, hero card): one plain sentence under the h1 —
"Connections: yes, since 2024. Certificates: no; browsers do not accept a
quantum-safe root yet." (Note the punctuation: tastemaker hard-bans em dashes
in shipped copy, so the verdict sentence uses a semicolon.)
**Rules**: landing-page-design's above-the-fold order (headline → the one
offer → proof) and its specificity rule ("never 'streamline'"); taste-skill's
plain-copy requirement; frontend-design's "words are design content, not
decoration".

### 2. Plot the count's history
The original arewefastyet is nothing but time-series; the bgrins template
shipped a burnup chart. This site audits daily (README) but shows one day:
"as of 2026-12-03". A flat line at 36 proves the PQ handshake switch is over;
the interesting series is the *certificate* road to 50.
**Change**: persist the daily pass/fail counts (data/ currently keeps only
per-day scan-candidates files [INFERENCE — no accumulated series yet]), then
render a no-JS inline-SVG sparkline in the hero.
**Rules**: web-design-engineer's "fabricated stats = never" — the series must
come from the real daily audits; UI/UX Pro Max chart rules (never rely on
color alone — label the two series with a legend, not just green/gray).

### 3. Publish the grading scale as a legend
arewewebyet defines a 7-level legend; arewelearningyet grades each category
green/yellow/red and says what a color means ("would you choose Rust for
this?"). Here `.badge.done/.changed/.inprogress/.planned/.warn/.fail` appear
with no legend; only the dot grid has a key.
**Change**: define the scale once on the methodology page and echo a compact
key wherever badges appear.
**Rules**: tastemaker's contrast contract — enumerate every badge pairing
(bg × fg) and mark each text-safe (≥ 4.5:1) or UI-safe (≥ 3.0:1); UI/UX Pro
Max's "no gray-on-gray" check applies to `.badge.planned/.inprogress`
(`--line-soft` bg on `--muted`/`--ink-soft` text is the pairing to measure
first); landing-page-design's semantic-token rule (badges reference tokens,
which they already do).

### 4. Freshness dates visible per row, not in tooltips
*(Superseded 2026-12-04: all freshness qualifiers were removed at user
direction — see docs/superpowers/specs/2026-12-04-night-grid-redesign.md.)*
areweideyet stamps every editor entry; arewelearningyet has an explicit
"check the dates" section. Here the review date lives in `title="no public
commitment, reviewed 2026-12-03"` — invisible on touch devices and in print.
**Change** (`_site/index.html` table, `.eta-cell`): render the reviewed date
as visible small text per row.
**Rules**: UI/UX Pro Max anti-pattern "reliance on hover only" — a `title`
tooltip is exactly that; tastemaker's interface craft rules (state visible
without pointer); Impeccable's audit would flag information reachable only by
hover.

### 5. A named "Missing:" section for roots with no plan
arewewaylandyet's most-quoted section is literally **Missing:**;
arewelearningyet runs "What is still missing" as a first-class card. Here the
most newsworthy fact — Stripe, Netflix, Wikipedia, Amazon sit behind roots
with no public PQ plan — is buried in a column note ("Unclear" means…).
**Change**: aggregate unclear roots × sites (already in `data/ownership.json`)
into a card listing the affected sites.
**Rules**: frontend-design's "ground the design in the subject matter" — for a
security tracker, the absent names *are* the subject; taste-skill's honesty
stance (real state, no smoothing).

### 6. FAQ-phrased headings answering real questions
arewewebyet's sections are questions: "Can I replace my Rails/Django/Laravel
app already?" Here headings describe the table ("Root certificates behind the
top 50 sites") instead of the reader's question.
**Change**: add question cards answered from existing methodology text —
"Should I worry today?", "What happens when Chrome's 2027 target lands?", "Is
my browser ready?"
**Rules**: landing-page-design A2/A4: "treat objections as a section, not a
footnote", six to twelve FAQ questions; its copy rule "be specific" governs
the answers (dates and counts, not reassurance); designer-skills'
information-architecture phase is where these get placed.

### 7. Replace the system-ui/Roboto default with a deliberate pairing
Three of the nine skills name the exact stack this site uses:
`system-ui, -apple-system, "Segoe UI", Roboto, sans-serif` is on
frontend-design's and landing-page-design's never-list, and web-design-
engineer's cliché table calls `system-ui` as display "demo page". Only
`--mono` is a deliberate choice here.
**Change**: one text face + one display face — candidates from
landing-page-design's allowed list (Geist, Manrope, Geist Mono for numerics)
or an editorial pick per frontend-design's "Elements of Typographic Style"
type-scale guidance — self-hosted woff2, `font-display: swap`, tabular-nums
kept for `.bignum`. Cap weights at semibold/bold (no 900). Keep line lengths
< 80 chars (`.why`'s 40rem already complies).
**Rules**: web-design-engineer's hard thresholds: font families ≤ 2, title/body
ratio ≥ 2.5× (`.bignum` at 2.8–4.2rem vs 1.3–1.8rem h1 clears it; the new
verdict sentence must not compete).

### 8. Retire the hero radial-gradient; the dot grid is the one bold element
frontend-design: "a big number with a small label, supporting stats, and a
gradient accent is the default treatment, so only use it if that's truly the
best option" — this hero is exactly that. landing-page-design: "Never use
gradients in backgrounds. Backgrounds are flat." The `radial-gradient(1100px
380px at 50% -120px, …)` on `body` is the tell. Impeccable's detector names
the same family (gradient washes as decoration).
**Change**: flat `--paper` background; promote the dot grid to the hero's one
orchestrated element (frontend-design: "spend your boldness in one place"):
per-dot anchors or a visible hover/tap reveal of the domain name (today it
lives only in `title=`), with ≥ 44×44px hit areas if dots become tappable
(UI/UX Pro Max touch rule). Also fix the SaaS-card-kit trait while here: `--radius: 14px`
on everything regardless of hierarchy — give nested elements the landing-
page-design nested-radius treatment (`inner = outer − gap`, min 2px).

### 9. One motion token, applied to every interactive element
The architecture is already Emil-correct: `--ease-out` curve, exact properties
(not `transition: all`), 160ms press duration, 0.97 `:active` scale, hover
behind `@media (hover:hover)`, `prefers-reduced-motion` kill switch.
**Change**: apply the same token and durations to the remaining interactions —
dots (125–200ms per Emil's tooltip band if they get a reveal), `.sitedrop`
summary toggle, table row hover. Add no entrance animation: the page is a
daily utility, and Emil's frequency test says a page someone checks daily
earns zero non-triggered motion.
**Rules**: tastemaker's `audit_motion.py` failure list becomes the acceptance
check (no `transition: all`, no ease-in on UI, no `scale(0)`, no layout-
property animation, no unstated > 300ms); UI/UX Pro Max: "one duration for
every transition" is the anti-pattern to avoid as this expands — keep press
at 160ms, reveals in the 125–200ms band.

### 10. Longevity: index listing + meta hygiene
Observed decay in the family: `arewesliceyet.com` dead, `areweaudioyet.com`
hijacked. The survivors are indexed (MozillaWiki Areweyet list, community
gists) and self-contained. Here: methodology.html ships
`<meta name="description" content="">` (empty), there is no `og:image`, and
the footer timestamp format disagrees with itself (methodology:
`2026-12-03T10:33:08+00:00`; pages: date-only). The footer and gridkey also
join meta strings with middle dots (`A · B · C`) — a named frontend-design
template tell; separators are fine in a key, but the footer reads as chrome.
**Change**: fill the description, add og:image, normalize to date-only,
rejoin footer meta with plain sentences or a table, submit the site to the
family indexes, keep data+code in-repo (already MIT/CC-BY) so a domain lapse
is survivable.

## Verification: run the detector on this site

Impeccable's CLI needs no LLM and scans plain HTML:

```bash
npx impeccable detect _site/          # 62 deterministic rules
npx impeccable detect --list-rules    # review the rule list first
```

Exit 2 = findings. Treat #7–#9 as done only when the scan is clean or each
remaining finding has a stated reason, per tastemaker's HIGH/MEDIUM policy.

## Suggested order

1 → 4 → 5 are copy-and-data only (an afternoon, biggest credibility gain);
2 needs a small data-plumbing change but is the family's core convention;
7 → 8 → 9 are the anti-slop visual pass; 3, 6, 10 fill in around them.
Run `npx impeccable detect _site/` before and after each batch.
