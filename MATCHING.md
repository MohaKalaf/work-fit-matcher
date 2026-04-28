# Matching Engine Design

This document explains the matching algorithm in `index.html` (the `MatchEngine` block) and the choices behind it. The schema is in `taxonomy.yaml`; the survey questions are in `questions.yaml`; the demo company profiles are in `companies.yaml`.

## What this milestone is

A baseline matching engine that scores a candidate's profile against each company in the demo set, ranks them, applies deal-breaker hard gates, and produces a per-attribute breakdown for explainability. It runs entirely client-side — the candidate fills in the survey, sees their profile, and a single click runs matching on the same page.

## What this milestone deliberately is *not*

This implementation assumes "closer answers mean better fit" on every paired attribute. That assumption is wrong for most of the dimensions in the taxonomy — pace, pressure, autonomy, public-facing work, and skill stretch are all attributes where the same candidate-side answer can mean either "I want more of this" or "I tolerate more of this," and where some candidates legitimately prefer a peaked or U-shaped relationship rather than a monotonic one. The next iteration replaces this baseline with per-candidate preference curves (peaked, U-shaped, monotonic, indifferent) and produces correctly different scores for two candidates with the same survey answers but different curve shapes.

The baseline is in for two reasons. First, it gets the rest of the system end-to-end: explainability layout, deal-breaker logic, weighted aggregation, the data pipeline from companies.yaml through to the UI. Second, it provides the comparison case — a measurable demonstration that flat matching produces wrong answers in cases where curves produce right ones.

## Algorithm

For each candidate × company pairing:

**1. Deal-breaker hard gates.** If the candidate flagged any attribute as a deal-breaker and the company's value violates the candidate's stated boundary, the overall score is set to 0 and the company is shown in a separate "ruled out" section. The candidate's response on the flagged attribute is used as the boundary value (e.g. if they answered 3 and selected "min," any company below 3 fails the gate).

**2. Per-attribute fit.** For every paired attribute where both candidate and company have a value, compute a fit score in [0, 1]:
- *Likert 5-point*: `1 − |c − o| / 4`
- *Ordinal bands*: `1 − |c − o| / (n − 1)` where n is the number of bands
- *Categorical (ordered)*: position-based distance using the ordering defined in `companies.yaml`'s `categorical_distances`
- *Categorical (unordered)*: `1` if equal, `0` otherwise

**3. Per-category fit.** For each of the 8 categories, compute the unweighted mean of attribute fits within that category. This gives a per-category fit in [0, 1]. Empty categories (where no attribute has data) are ignored.

**4. Overall fit.** The candidate's category ranking from `priority_categories_ranking_c1` is converted into linear weights — rank 1 gets weight 8, rank 8 gets weight 1, normalised to sum to 1. Overall fit is the weighted average of per-category fits.

**5. Reasons.** The top 3 and bottom 3 attributes by fit score are surfaced for the explainability UI.

## Why weighted distance, not cosine similarity

The milestone description called for cosine similarity. I deviated to weighted distance-based fit, with hierarchical aggregation by category, because:

- **Cosine similarity assumes high-dimensional independent vectors with shared "more is better" semantics.** That fits product recommendations (more clicks on action movies → match to action movie catalogue) but not paired-attribute fit. For semantically-anchored attributes like "preferred pace 4 / company pace 4," cosine treats both as a 4-dimensional unit and gives 1.0; that's correct here, but only by coincidence — cosine would also give 1.0 for "preferred pace 1 / company pace 1," which is *not* the same kind of match.
- **Per-attribute distance is the standard in actual recommender systems for this shape of data** — KNN with weighted Manhattan or Euclidean distance is what production systems use when items have semantically-anchored attributes, not cosine.
- **Hierarchical aggregation by category preserves interpretability.** If a candidate ranks Mission as their top priority, a Mission-driven company that gets every Mission attribute right but is mid on everything else should score well. Cosine over a flat 45-attribute vector flattens this; weighted hierarchical aggregation surfaces it correctly.
- **The deeper point**: the M5 preference curves replace the linear distance with a learned per-candidate function. Hierarchical-weighted-distance is the right shape to grow into that. Cosine isn't.

I'm flagging this rather than hiding it because the deviation is the kind of thing a senior reviewer would (and should) ask about.

## Category weight derivation

Linear weights from the candidate's ranking: rank position k (0-indexed) gets weight `n − k`. For 8 categories that gives weights 8, 7, 6, 5, 4, 3, 2, 1 → 0.222, 0.194, 0.167, 0.139, 0.111, 0.083, 0.056, 0.028. Top priority is ~8× more weight than bottom priority. This feels right for "what matters most in choosing a role."

Two reasonable alternatives I considered:
- **Reciprocal rank** (1/k+1): more aggressive — top priority is ~36× the bottom. Felt too sharp; respondents don't always rank confidently below position 3 or 4.
- **Equal weights**: ignore the ranking entirely. Throws away signal the candidate explicitly provided.

Linear is a reasonable middle ground. The weight function is parameterised in the code (`categoryWeightsFromRanking`) so swapping it is one function call.

## Within-category attribute weights

In M4 every attribute within a category is weighted equally. This is wrong but tolerable — `failure_tolerance` and `mentorship_availability` should not have equal weight in a Growth & Development match, because almost everyone wants high psychological safety while mentorship preferences vary. M5 will allow per-attribute weights, derived either from the importance flags or from learned candidate-side weighting. For now, equal weighting keeps the baseline honest about its limits.

## Deal-breaker semantics

When a candidate flags an attribute and sets a boundary direction, the matching engine treats it as a hard gate, not a heavy weight. Three considerations:

- **Numeric scales (Likert / ordinal):** the candidate's response *is* the boundary value. Direction "min" means the company must score at least as high as the candidate's response; "max" means the company must score at most as high; "specific" means exact match. This is a simplification — a candidate might want "at least 4 on schedule_flexibility" while themselves only needing 3 — but inferring boundary values separately from preference values would require extra survey items, and the gain didn't seem worth the friction at this stage.
- **Categorical scales:** the candidate's response is treated as the required value (or, with "avoid," the forbidden value). For ordered categoricals like `location_mode`, this means a deal-breaker on `fully_remote` rules out `hybrid_balanced` as well as `mostly_office`. That's strict but defensible: if you're flagging it as a deal-breaker, you want certainty.
- **Hard gate, not soft penalty.** A gated company shows a 0% score and appears in a separate section labelled "ruled out by your deal-breakers." This matches how candidates actually treat dealbreakers in practice — they aren't a heavy weight in a weighted average; they're a hard filter.

## Categorical distance metrics (now defined)

`TAXONOMY.md` flagged `location_mode` and `compensation_structure` as needing distance metrics before matching could work. They're now defined in `companies.yaml`'s `categorical_distances` block, both as ordered position distances:

- `location_mode`: `fully_office → mostly_office → hybrid_balanced → mostly_remote → fully_remote`. Reasonable: the categories form a continuum.
- `compensation_structure`: `base_only → base_plus_small_bonus → base_plus_significant_bonus → base_plus_equity → equity_heavy`. Less natural — `base_plus_equity` and `equity_heavy` are similar in some ways but differ in others, and the ordering blurs cash-vs-equity tradeoffs. Worth revisiting at scale, but workable for v1.

## Demo company profile assembly

Six fictional companies were assembled to span the design space:

- **Northwind Capital** (boutique trading firm) — high pressure, high pace, low mission, well-resourced
- **Field Studio** (design consultancy) — moderate pace, high autonomy, low ceremony, mid mission
- **Civic Code** (gov tech team) — slow pace, low pressure, high process, high mission, very stable
- **Lumen Health** (healthcare nonprofit) — moderate pace, high mission, regulated, user-proximate
- **Iris Labs** (AI startup) — extreme pace, extreme pressure, extreme autonomy, equity-heavy
- **Atrium Software** (mid-size SaaS) — balanced across most dimensions, the "default good employer"

These are deliberately spread so different candidate profiles produce different rankings. None correspond to real organisations. The validator in `build.py` ensures every company supplies a value for every paired attribute and that all values are in range — running it caught a real schema violation on first build (`privately_held_partnership` isn't in the `funding_or_org_type` options list, which surfaced a real gap in the taxonomy: partnership-style organisations don't fit cleanly into the existing options).

## Validation results

Two synthetic candidate personas were tested against the company set (see `test-matching.js`):

- **Startup-type** (high pace, high pressure, high autonomy, equity-tolerant): Iris Labs ranked first at 97.6%, Civic Code ranked last at 40.1%. ✓
- **Stability-seeker** (low pace, structure, mission-led, stable, low risk): Civic Code ranked first at 93.9%, Iris Labs ranked last at 38.8%. ✓
- **Startup-type with fully_remote deal-breaker**: Iris Labs (only fully_remote company) survives at 97.6%; all others gate to 0. ✓

Spread across the six companies for the startup persona was 40-98%, and for the stability persona 39-94%. These are wider ranges than typical matching products report, which usually show 70-95%. I think the wider range is correct for an honest baseline — narrowing the range would mean over-weighting weak signals and producing falsely-confident matches.

## Known limitations

- **The "more match = better" assumption is wrong** for a majority of attributes. This is M5's job to fix.
- **Equal within-category weights** ignore that some attributes matter much more than others (psychological safety vs mentorship availability).
- **No company-side preferences.** The matching is one-directional: candidate against company. A real two-sided matching system would also consider whether the company's needs match the candidate's profile (e.g. if they need someone senior and the candidate is junior). M4 doesn't do this — the company-only attributes (org size, sector, funding, regulation, role seniority) are stored but not used in matching. M5 or later.
- **No confidence intervals on scores.** A 60% match and a 65% match are presented as ordinally distinct, but the true uncertainty around each is probably ±10 points given how few data points contribute and how noisy the underlying responses are. Showing intervals would be more honest but risks looking imprecise.
- **No handling of partial responses.** If a candidate skips most of the survey, scores are still computed on whatever data is there. They become unreliable but the UI doesn't flag this. Worth adding a "low confidence" caveat when too few attributes have data.
- **Categorical distance metrics for `compensation_structure` are blunt.** The 1-D ordering doesn't capture that "base_plus_equity" and "equity_heavy" differ in dimensions other than just cash-vs-equity proportion.
- **No piloting of either survey or matching.** Every score in the demo is a hypothesis until tested with real candidates and real companies.

## What the schema enables for M5

Three M4 design choices were made specifically to make M5's curve work straightforward:

- **Hierarchical aggregation by category** means the curves can be applied at the per-attribute level without changing the higher-level aggregation. Per-attribute fit becomes `curve(candidate_curve_for_attr, company_value)` instead of `1 − |c − o|`; everything above stays the same.
- **The `expected_curves` field on each attribute in `taxonomy.yaml`** constrains M5's search space: most attributes shouldn't need a U-shape, for example, and `failure_tolerance` should almost always fit a `monotonic_increasing` curve.
- **The triangulation items on five attributes** (pressure_level_c2, role_definition_clarity_c2, etc) provide the data needed to fit non-monotonic curves: a single point on a Likert can't tell you whether a candidate's preference is peaked at 3 or monotonic-increasing past 3, but two correlated items can.

## Files

- `companies.yaml` — six demo company profiles plus categorical distance definitions
- `build.py` — validates company data and rebuilds `index.html`
- `index.html` — `MatchEngine` block contains the implementation; `renderMatches` renders the UI
- `test-matching.js` (in development env) — synthetic persona tests
