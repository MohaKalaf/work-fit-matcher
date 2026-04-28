# Preference Curve Engine

This document explains the design of the preference curve engine in `index.html` (the `CurveEngine` block) and the choices behind it. The matching engine that consumes these curves is documented in `MATCHING.md`; the attribute schema in `TAXONOMY.md`; the survey items that feed the curves in `QUESTION_DESIGN.md`.

## What this milestone is

This is the milestone the entire project was pointing at. It replaces the M4 assumption — that closer answers mean better fit on every attribute — with attribute-specific preference curves inferred per candidate. The matching engine now scores companies against the *shape* of a candidate's preference rather than against their raw response.

The flagship demonstration: two candidates give the same answer of 5 on `pressure_level_c1` ("how much pressure helps you thrive"). Candidate A also reports a remembered concrete experience of 5 on `pressure_level_c2`. Candidate B reports a remembered experience of 1. Against the same high-pressure company (value = 5), A scores 100% and B scores 42.9%. This is a 57-percentage-point spread for the same preference answer, and it's the right answer: A has demonstrated they thrive in high-pressure environments and want more, while B is reporting an aspirational preference they haven't tested.

## Curve types

Five curves are supported, the same set declared in `taxonomy.yaml`'s `curve_types`:

- **monotonic_increasing**: more is better. `failure_tolerance` is the canonical example — almost everyone wants higher psychological safety, and "less safety" is rarely a real preference.
- **monotonic_decreasing**: less is better. Less common but real for attributes like `after_hours_contact_norm` for many candidates.
- **peaked**: there's a sweet spot. Distance from it on either side hurts. The dominant pattern across most pace, autonomy, and interaction attributes — the same person is energised by some pace and drained by too much.
- **u_shaped**: extremes preferred, middle worst. Rare. Genuinely shows up for things like `org_stage_preference` (some candidates want either pre-seed chaos or large-scale stability, and middle-stage growth is the worst of both worlds).
- **indifferent**: no strong preference detected. Returns a flat 1.0 fit. The honest answer when signal is too weak to support anything else.

## Inference rules

The engine picks a curve type per attribute per candidate using a four-rule cascade. Each rule produces a curve and a confidence score. Higher-rule matches take precedence over lower ones.

### Rule 1: triangulation items

Five attributes have second candidate-side items (`pressure_level_c2`, `role_definition_clarity_c2`, `communication_directness_c2`, `feedback_directness_c2`, `skill_stretch_c2`). When both items have responses, the relationship between them disambiguates the curve.

For most triangulated attributes, c1 captures stated preference and c2 captures something different — remembered concrete experience, reaction in a specific situation, or a related sub-aspect. The engine treats agreement as confirmatory (high confidence) and divergence as a signal of either uncalibrated preference or genuine non-monotonicity.

The four sub-rules:

- Both responses high (≥4): `monotonic_increasing`, confidence 0.7-0.9 depending on agreement
- Both responses low (≤2): `monotonic_decreasing`, confidence 0.7-0.9
- Both responses near midpoint (within 1 of 3): `peaked` at 3, confidence 0.7-0.9
- Divergent responses (≥2 apart): `peaked` at the midpoint of the two responses, confidence 0.5

The divergence rule is the heart of the pressure demo. A candidate answering 5 on preference and 1 on experience gets a peaked curve at 3 — the engine treats their stated preference as untested, not wrong, and softens the match score for high-pressure companies accordingly.

### Rule 2: single-item inference

For attributes without triangulation, the engine uses the response position together with the `expected_curves` constraint from the taxonomy. Most attributes declare 2-3 plausible curves; this rule picks among them.

- Strong high (5) + monotonic_increasing in expected → monotonic_increasing, confidence 0.6
- Strong low (1) + monotonic_decreasing in expected → monotonic_decreasing, confidence 0.6
- Otherwise + peaked in expected → peaked at the response value, confidence 0.55
- Mid-high or mid-low responses fall through to weaker monotonic curves at confidence 0.5

For attributes where `expected_curves` lists only one curve type (`failure_tolerance`, `mission_alignment_importance`, etc), that curve is picked regardless of response value at confidence 0.65. This encodes the prior that some attributes have near-universal directional preference; a candidate answering 3 on `failure_tolerance` doesn't suddenly want a punitive culture, they just want middling psychological safety.

### Rule 3: deal-breaker boundary

When a candidate flags an attribute as a deal-breaker and sets a boundary direction, that direction is the strongest available signal:

- Boundary direction "min" → `monotonic_increasing`, confidence 0.9
- Boundary direction "max" → `monotonic_decreasing`, confidence 0.9
- Boundary direction "specific" → `peaked` at the candidate's value with tolerance 0, confidence 0.95

Tolerance 0 on the peaked curve means a tight peak — anything off-target loses score quickly. This matches the semantic of "specific value": if you said the value has to be exactly X, off-target should hurt.

This rule fires *before* triangulation if the candidate has flagged the attribute. The candidate has explicitly told us the curve shape; we shouldn't second-guess them with weaker inference.

### Rule 4: fallback

If no rule matches (typically when a candidate skips the attribute entirely), return `indifferent` at confidence 0.3. Better than guessing.

## Curve evaluation

Once a curve is inferred, evaluating it against a company value is straightforward.

For `monotonic_increasing`: `(value - 1) / 4` — fit rises linearly from 0 at value 1 to 1 at value 5.

For `monotonic_decreasing`: `(5 - value) / 4` — symmetric.

For `peaked`: `max(0, 1 - distance / (tolerance + 2))`. Tolerance defaults to 1.5 for triangulated and 1.5 for response-position curves; deal-breaker `specific` boundaries use tolerance 0.

For `u_shaped`: `min(1, |value - 3| / 2)` — inverse of peaked at midpoint.

For `indifferent`: flat 1.0.

For ordinal_bands attributes with band counts other than 5, the company value is linearly remapped to the 1-5 range before evaluation. This is honest about the underlying continuum: "11-50 employees" sits at position 2 of 5, normalised to 2.0 on the Likert scale, which the curves can handle directly.

For categorical attributes (`location_mode`, `compensation_structure`), curves don't apply — the engine falls back to the M4 categorical distance metrics. Curves model preference shapes along a numeric axis; that doesn't translate to "remote vs office" without imposing an arbitrary ordering. The M4 ordered-position fallback is honest about that.

## Why rule-based, not learned

The standard answer for inferring preference curves is to learn them from data — fit a curve per candidate per attribute by maximum likelihood against observed satisfaction outcomes. We don't have any of that data. The engine is rule-based because rule-based is the right starting point when:

- We have zero candidate response data
- We have zero outcome data (job satisfaction, retention, performance) to calibrate against
- The rules can be grounded in the existing literature on person-environment fit and the explicit `expected_curves` constraints baked into the taxonomy
- Replacing rules with learned curves later is a clean swap if and when data appears

The rules I've encoded are conservative. Confidence tops out at 0.95 (deal-breaker `specific`) and floors at 0.3 (fallback). The midpoint-divergence rule deliberately produces a *peaked* curve rather than picking either monotonic direction — this is the "I don't know which way to interpret this" answer, and it's the right answer when stated preference and experience disagree.

## What this means for the pressure demo

The brief flagged the pressure example as the hard case: "pressure may help one person thrive and flourish, whilst causing stress to others." With the curve engine in place:

- A candidate who says they want high pressure (c1=5) AND has thrived in it (c2=5) gets a `monotonic_increasing` curve. They score 100% against a high-pressure company.
- A candidate who says they want high pressure (c1=5) but reports a low-pressure recent project (c2=1) gets a `peaked` curve at 3. They score 42.9% against a high-pressure company.
- A candidate who says they prefer moderate pressure (c1=3) and reports a moderate-pressure project (c2=3) gets a `peaked` curve at 3. They score 100% against a moderate-pressure company and ~43% against extremes.
- A candidate who says they hate pressure (c1=1) gets a `monotonic_decreasing` curve. They score 100% against a low-pressure company and 0% against a max-pressure one.

Same-answer candidates get correctly different scores. The matching engine finally does what the brief asked for.

## Validation results

Six test scenarios in `test-curves.js` (development environment), all passing:

1. **Flagship pressure demo**: Candidate A (5,5) and B (5,1) get monotonic_increasing vs peaked, and 100% vs 42.9% against a high-pressure company. ✓
2. **Triangulation midpoint**: Candidate (3,3) gets peaked at 3 with the right shape (1 → 0.43, 3 → 1.0, 5 → 0.43). ✓
3. **Asymmetric attribute (`failure_tolerance`)**: Single response of 3 still maps to `monotonic_increasing` because `expected_curves` only allows that. ✓
4. **Deal-breaker boundary precedence**: Min-direction boundary forces `monotonic_increasing` regardless of c1 value. ✓
5. **End-to-end via MatchEngine**: Curve metadata flows through to per-attribute fit and into the breakdown UI. ✓
6. **Regression on M4 personas**: Startup-type still ranks Iris Labs first; stability-seeker still ranks Civic Code first. Rankings shifted slightly (Iris Labs went 97.6% → 92.9% for the startup persona) which is expected — the engine is doing more nuanced work now. Relative ordering preserved. ✓

## What changed in the UI

The matches screen now shows the inferred curve in each per-attribute breakdown row: "more is better for you," "you prefer around 3, tighter near it," etc. This is the explainability layer the project needs — a candidate seeing 80% match against a company can drill in and see exactly what shape the engine inferred for their preferences and why a specific company value did or didn't fit it.

The matches caveat changed from "this is a baseline that the next milestone will fix" to "here's how matching works." The system now does the thing the brief asked for.

## Known limitations and honest caveats

- **Rule-based, not learned.** Already discussed. The curves I've encoded are reasonable defaults, not optimised against any outcome metric. If real candidate data + satisfaction outcomes appeared, the natural next step would be to learn curve parameters per attribute (peak position, tolerance, monotonic slope) and per candidate.
- **The triangulation interpretation is a simplification.** I've treated c2 across all five triangulated attributes as if it were the same kind of secondary signal — generally "remembered concrete experience" — and applied a uniform agreement/divergence logic. In reality, some triangulation items measure related sub-aspects rather than experience (e.g. `feedback_directness_c2` asks about giving feedback while c1 asks about receiving it, and the two can legitimately diverge without it being uncalibrated preference). A more careful engine would interpret each triangulation pair according to its design intent. For v1 the uniform rule is good enough to demonstrate the pattern; it would need refining before deployment.
- **Confidence is not surfaced to the user.** The engine produces a confidence score per inferred curve but doesn't show it in the UI. The right UX for confidence — "we're not very sure of this curve, take the match score with a grain of salt" — needs more thought. For now confidence is internal metadata, used to support comparisons but not displayed.
- **Within-category attribute weights are still equal.** This was a known limitation in M4 and remains in M5. A candidate with a high-confidence curve on an important attribute and a low-confidence curve on a less important one currently has both contributing equally to category fit. Confidence-weighting (or importance-flag-weighting) would be a clean next step.
- **The peaked curve's tolerance defaults are hand-picked.** Tolerance 1.5 for triangulation and response-position curves, 0 for deal-breaker `specific` boundaries. These produce reasonable shapes but were chosen by feel rather than fit to data. They're the obvious thing to learn first if real data appeared.
- **No cross-attribute interactions.** A candidate's preference on `work_pace` probably correlates with their preference on `pressure_level`, and treating them independently throws away signal. A real engine would model the joint distribution. Not in scope for this milestone.
- **The startup persona's score against Iris Labs dropped from 97.6% to 92.9%.** This is expected behaviour — the curves are correctly applying tolerance to peaked preferences and stricter shape-matching to monotonic ones. But it does mean published results from M4 are no longer the same numbers under M5. That's correct, just worth flagging.

## Files

- `index.html` — `CurveEngine` block contains the implementation; `MatchEngine` consumes it
- `test-curves.js` (dev environment) — six test scenarios covering the flagship demo and edge cases
- `taxonomy.yaml` — `expected_curves` field on each paired attribute constrains the inference search space
