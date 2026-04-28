# Explainability Layer

This document explains the design of the explainability layer added in M6 — the components that turn an opaque match score into something a candidate can actually interrogate. The matching engine that produces the underlying scores is documented in `MATCHING.md`; the curve engine that shapes per-attribute fit is in `CURVES.md`.

## Why this milestone matters

A match score with no explanation is useless. Most matching products show a percentage and call it a day, which produces two failure modes: candidates either over-trust a score they can't interrogate, or dismiss a low score without knowing whether it was driven by something they care about or something they don't. Either way, the score does no real work.

The whole project's pitch — that this matcher does something subtler than weighted similarity — only lands if a candidate can see *what* it's doing. M6 is the milestone that proves the engine is doing the thing it claims to be doing.

## What's in the explainability layer

Four components, each answering a different question a candidate might ask. All of them appear in the per-match breakdown, accessed by clicking "See breakdown" on any match card.

### 1. Headline reasons (the one-line summary)

Answers: *Why did this company get this overall percentage?*

A single sentence at the top of every breakdown:

> Why this score: strong on **growth & development** (87% fit), weaker on **stability & risk** (32%).

The engine picks the highest-weighted category that scored well (≥0.7) and the highest-weighted category that scored poorly (<0.5). The "highest-weighted" framing matters: showing "weaker on stability & risk" is more useful for a candidate who ranked stability high than for one who ranked it low. For a low-ranking candidate the same gap is informational rather than concerning, and the headline stays accurate.

When a match is uniformly mid-range — no category above 0.7 and none below 0.5 — the headline says "mixed across categories — no single area dominates." This is more honest than fabricating a strongest/weakest pair from the noise.

### 2. Category contributions (the weighted breakdown)

Answers: *How does the overall percentage decompose?*

A list of all eight categories, sorted by the candidate's priority weight (descending), each shown with:
- The category name
- The weight (e.g. "22% weight" — the candidate-derived priority weighting)
- A horizontal fit bar
- The fit percentage as a number

This is the audit view. A candidate looking at a 76% match can see exactly which categories pulled it up and which dragged it down, and whether the dragging-down categories are ones they'd weighted heavily or not. The weight labels matter: a 30% fit on a category weighted 3% is a non-issue, while a 70% fit on a category weighted 22% might be the most decisive factor in whether to take the job.

Categories are sorted by weight, not by fit. This is deliberate. Sorting by fit would foreground attributes the candidate said matter least (because those are the ones most likely to differ wildly). Sorting by weight foregrounds what the candidate actually cares about.

### 3. Inline curve visualisations (the shape view)

Answers: *What does my preference curve actually look like for this attribute, and where does the company sit on it?*

A small SVG (64×24px) appears next to each attribute name in the top-fits and biggest-gaps lists. The line is the candidate's inferred preference curve across the 1-5 range; a circle marker shows the company's value, with a dotted vertical line dropping to the x-axis.

The shape tells the candidate at a glance whether their curve is monotonic, peaked, or U-shaped. The marker position tells them where the company sits. The marker height tells them what fit that produces. Three pieces of information in a single 64×24 pixel box, scannable without reading text.

For categorical attributes (`location_mode`, `compensation_structure`) and `indifferent` curves, the viz is suppressed — there's no meaningful curve to draw.

This is the component that distinguishes the explainability layer from typical matching products. Most matching tools show a number; very few show the *shape* of the underlying preference. The shape is the entire point of M5; M6 makes it visible.

### 4. Curve descriptions (the text fallback)

Answers: *What is my curve, in plain words?*

The detail row under each attribute name still carries the human-readable curve description: "more is better for you," "you prefer around 4, tighter near it," "you prefer extremes, not the middle." This was added in M5; M6 keeps it because text and visual reinforce each other — a candidate who can't see the SVG (screen reader, low bandwidth) gets the same information from the description.

The two are deliberately redundant. Different candidates will rely on different parts.

## Design choices worth flagging

**No confidence indicator in the UI.** The curve engine produces a confidence score per inferred curve (0.3 for fallback, 0.95 for deal-breaker `specific`), and I considered surfacing this — a faded curve viz for low-confidence inferences, or a small "?" icon. I left it out of M6 because the right UX for "we're not very sure of this curve" needs more thought than I want to throw at it without piloting. Showing confidence numerically risks people anchoring on the false precision of "0.7"; showing it visually risks suggesting a hierarchy of trustworthiness that isn't really there. For now confidence is internal metadata used to support comparisons but not displayed. Worth revisiting.

**Headline reasons name categories, not specific attributes.** Earlier drafts surfaced specific attributes ("strong on failure tolerance, weaker on hours expectation"). Categories felt right for the headline, attributes for the lists below. A category-level summary is what a candidate skimming through six matches needs; attribute-level detail is what they need when they've stopped to look at one. Different cognitive zoom levels.

**Contribution bars use a single colour, not a gradient or a "good/bad" split.** I considered colouring fits above 70% green and below 30% red. Decided against — accent + grey is enough to read, and tinted-by-quality colouring tends to make every match look like a binary verdict ("good" / "bad" / "fine"). Match scores are continuous and the UI should respect that.

**Sort by weight, not by fit.** Already discussed. The trade-off: someone scanning the list sees their priorities first, but doesn't immediately see which categories were the most surprising or decisive. I think weight-sorted is right because the question "did this company score well on what I care about?" is the more important one. Fit-sorted would answer "what's most likely to have driven this score?" which is interesting but secondary.

**Curve viz is small and inline, not a separate panel.** Earlier drafts had a larger expandable curve view per attribute. The smaller inline version forces the curve to be a quickly-scannable visual element rather than a thing you stop and study. If the project ever wanted a deeper drill-down, a click-to-zoom on the SVG would be the natural next step.

## Validation

Twenty-four assertions in `test-explainability.js` (development environment), all passing. Walks the full survey, opens the first match's breakdown, and asserts:

- Headline reasons render and contain the expected framing
- Eight category contribution rows appear, sorted by weight (verified: first=22%, last=3%)
- Each contribution row has the four expected sub-elements (name, weight label, bar, fit %)
- Six inline curve visualisations render (top 3 + bottom 3 attributes) with both a polyline and a marker circle
- Detail rows still carry curve descriptions
- Toggle correctly hides and re-renders the breakdown

Plus all M3, M4, M5 regression tests still pass.

## Known limitations

- **No confidence shown.** As discussed.
- **No counterfactual explanations.** "If you were a 4 instead of a 5 on pressure, this match would be 78% instead of 82%" would be powerful but adds substantial UX complexity. Worth doing in v2.
- **Headline reasons rely on hardcoded thresholds (≥0.7 and <0.5).** These are reasonable but arbitrary. A more principled version would use the distribution of category fits across all matches to find what's a "strong" or "weak" hit relative to the full set.
- **No comparison view.** A candidate can't currently say "show me why match A scored higher than match B." That's a separate feature and would need its own design.
- **The curve viz doesn't show axis labels.** It's deliberately compact — the marker conveys "where the company sits" without needing an explicit "1 to 5" axis. If the viz expanded to a fuller drill-down view, axis labels would matter.
- **Categorical attributes get no viz.** This is correct behaviour but produces a slightly inconsistent visual rhythm. A small categorical indicator (e.g. a discrete bar showing match/mismatch) would be one solution; not in scope for M6.
- **Mobile layout is dense.** The contribution bars work but are tight on narrow screens. The breakpoint at 480px reduces the column widths but doesn't restructure the grid; a stacked layout might be better for very narrow phones.

## What this milestone enables

Beyond just being a better UI for inspecting matches, the explainability layer unlocks two things downstream:

- **Honest dialogue with the matching engine's flaws.** When a match looks wrong, a candidate (or a reviewer) can see exactly why. This is what makes the system improvable. Without explainability, "the match is wrong" is just a complaint; with explainability, it's a bug report against a specific component (curve, weight, attribute).
- **A foundation for two-sided matching.** A future version that also matches the *company's* needs against the *candidate's* profile would use the same UI scaffolding — category contributions and curve visualisations work the same way for an inverted match. M6's components were built with that in mind, even though M5 only does one direction.

## Files

- `index.html` — `renderBreakdown`, `renderHeadlineReasons`, `renderCategoryContributions`, `renderCurveViz`, `renderReasonRow` together implement the explainability layer
- `test-explainability.js` (dev environment) — 24 assertions covering all four components
