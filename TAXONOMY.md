# Taxonomy Design Rationale

This document explains the choices baked into `taxonomy.yaml` — what's in, what was cut, and what the schema is set up to support downstream.

## Design philosophy

The taxonomy is grounded in **person-environment (P-E) fit theory**: the idea that work outcomes depend less on absolute candidate quality or company quality and more on the match between candidate preferences and company conditions. Two implications follow:

1. Most attributes should be **paired** — the same dimension is asked of both sides, in side-specific framing — so we can score directly on alignment rather than via a proxy.
2. The matching function must accommodate **non-monotonic preferences**. The brief's flagship example ("pressure helps one person thrive and stresses another") is not an edge case; it's the dominant pattern across attributes like pace, autonomy, public-facing work, conflict, and skill stretch. The schema therefore tags every attribute with the curve types we expect to see (`monotonic_increasing`, `monotonic_decreasing`, `peaked`, `u_shaped`, `indifferent`), so the matching engine in M5 can fit a per-candidate curve per attribute rather than assuming "more is always better."

## Why these eight categories

The categories cover the dimensions that recur most consistently across organisational psychology, careers research, and the kind of qualitative themes that come up when 10,000 people describe environments where they thrived or struggled.

- **Pace & Intensity** — speed, pressure, deadlines, switching. The most preference-variable cluster.
- **Autonomy & Structure** — direction, oversight, process, role clarity. Closely linked to job satisfaction in the literature and the area where mismatch is most often felt early.
- **Collaboration & Social** — interaction load, team configuration, public-facing exposure. Captures the introvert/extrovert axis without naming it.
- **Communication Style** — sync/async, written/verbal, directness. Often invisible in job descriptions but a frequent source of friction.
- **Growth & Development** — feedback, learning, mentorship, stretch, progression, psychological safety.
- **Mission & Meaning** — alignment, impact visibility, ethics, user proximity. Increasingly important and not interchangeable with the others.
- **Work-Life & Environment** — hours, flexibility, location, travel, after-hours norms, physical setting.
- **Stability & Risk** — org stage, role volatility, financial stability, compensation structure.

Eight is small enough to ask candidates to rank them (which we do, via `priority_categories_ranking`), and large enough that no single category dominates.

## What was considered and cut

Several attributes were deliberately excluded from v1 to keep the schema clean:

- **Compensation amount** — intentionally absent. Salary ranges belong in role-specific fields, not in environmental fit. Including them muddies the matching signal and makes the schema feel transactional.
- **Skills / domain expertise** — also intentionally absent. This taxonomy is about *fit*, not *capability*. A separate skills layer should sit alongside it.
- **Demographic attributes** — out of scope for fit matching; raises legal and ethical issues that need their own treatment.
- **DEI-specific attributes** (e.g. representation, ERG availability) — intentionally deferred. Important, but require careful design to avoid tokenism; better as a v2 category once the core is validated.
- **Workload-volume vs. pace vs. pressure** — easy to collapse, but they behave differently in practice. A role can be high-pace but low-pressure (fast-moving but low-stakes), or low-pace but high-pressure (slow but heavy consequence). Kept separate.
- **Several near-duplicates** — `urgency_norm` (folded into `pressure_level` and `deadline_density`), `collaboration_mode` (folded into `interaction_frequency` and `solo_vs_group_balance`), `work_life_separation` (folded into `after_hours_contact_norm`).

## Paired vs. asymmetric decisions

Of the 50 attributes asked of each side, 45 are paired and 5 are unique to each side. The asymmetric ones fall into two patterns:

- **Candidate-only**: meta-preferences (category ranking, deal-breakers, free-text reflections) and self-description (career stage). These shape *how* matching is weighted rather than *what* is matched.
- **Company-only**: organisational facts (headcount, sector, funding type, regulatory environment, role seniority). Some of these inform pairings indirectly — e.g. `regulatory_environment` should nudge expectations on `process_formality` and `role_definition_clarity` — but they aren't preference dimensions in their own right.

A few paired attributes are *informally asymmetric*: `mission_alignment_importance` and `ethics_considerations_weight` ask the candidate how important it is and ask the company how strong/central it is. The matching function multiplies these rather than comparing them directly.

## Importance flagging

Most paired attributes carry `importance_flaggable: true`. This lets a candidate optionally promote any of them to "must-have" / "deal-breaker" status via the `deal_breakers` candidate-only attribute. The matching engine in M5 should treat a deal-breaker mismatch as a hard gate (zero overall score) rather than just a heavily-weighted soft signal. A small number of attributes are flagged `false` because their absolute level matters less than the relative match (e.g. written-vs-verbal preference is rarely a deal-breaker, even when it's a real preference).

## Scale-type choices

Most attributes use a **5-point Likert** with attribute-specific anchors. A few use ordinal bands (team size, hours, headcount, org stage) where the underlying quantity is naturally discrete. Two use **categorical** scales (`location_mode`, `compensation_structure`) where the options aren't strictly ordered and need a custom distance metric in scoring — adjacent options should score closer than far ones, but this needs definition rather than assumption. `industry_sector` is **multi-select**, `priority_categories_ranking` is a **ranking**, and the two free-text candidate-only fields capture qualitative signal that M2's question-design phase will figure out how to parse.

## What the schema enables downstream

- **M2 (questions):** Each paired attribute carries `candidate_framing` and `company_framing` strings as *seed* questions. M2 should expand each into one or two well-designed survey items, applying market-research principles (balanced anchors, neutral phrasing, no double-barrels), and version them in `questions.json`.
- **M3 (survey UI):** The schema is the source of truth — the front end should render directly from it so adding an attribute means editing YAML, not editing UI code.
- **M4 (baseline matching):** Weighted cosine similarity over normalised attribute scores, weighted by category ranking and importance flags.
- **M5 (preference curves):** For each candidate × paired-attribute, fit one of the curve types in `curve_types`. The `expected_curves` field on each attribute constrains the search space — most attributes should not need a U-shape, for example.
- **M6 (explainability):** Because every score is a weighted sum of per-attribute fits, every match score decomposes cleanly into per-attribute contributions. The UI just needs to render this.

## Scaling from 50 to 500

The brief's eventual target is ~500 attributes per side. A few notes on how this taxonomy is set up to scale:

- **Categories stay constant.** Eight categories are about right for human cognition; growing past that hurts ranking accuracy. Going to 500 attributes means roughly 50–80 per category, not 50 categories.
- **Within categories, branching.** Most categories naturally subdivide. `Communication Style` splits into written sub-style, verbal sub-style, decision communication, performance communication, conflict communication, etc. The current schema is a clean trunk; v2 attaches branches.
- **Expected curves change at scale.** With 50 attributes, curves are mostly chosen by hand from the `expected_curves` shortlist. With 500, curves should be *learned* from observed candidate distributions. The taxonomy should record those distributions over time.
- **Question count grows faster than attribute count.** 500 attributes won't mean 500 questions — some attributes will need 2–3 questions to triangulate (e.g. attention-check pairs, forced-choice between two attributes that often correlate spuriously). Budget for this in the question bank.
- **Free-text fields become training data.** The two candidate-only free-text fields (`previous_thrived_in`, `previous_struggled_in`) become extremely valuable at scale: they're a way to validate that the structured questions are capturing what people actually mean. If the structured profile and the free-text reflection contradict each other, the structured questions need work.
- **Validation > more questions.** At 500, the binding constraint won't be "do we have enough questions" but "are the questions measuring what we think they're measuring." Test-retest reliability per attribute, internal consistency within categories, and predictive validity against actual job satisfaction outcomes are the things to instrument.

## Known gaps and open questions

- **No accessibility / accommodations dimension yet.** Should sit either as its own category or as flags on relevant attributes (e.g. physical environment, schedule flexibility). Needs care to do well.
- **Cultural background and norms vary.** Directness norms, conflict norms, and after-hours norms are all culturally variable. The Likert anchors as written assume a roughly Western/Anglophone baseline. International deployment would need anchor recalibration.
- **Categorical-scale distance metrics undefined.** `location_mode` and `compensation_structure` need explicit distance functions before M4 matching. Stub them in the schema or in matching config.
- **No temporal dimension.** A candidate's preferences shift over career stages and life events. v1 treats them as static. v2 might version candidate profiles and let people re-take the survey periodically.
- **Pairing assumptions need testing.** A few attributes are paired on the assumption that candidate preference and company reality are directly comparable on the same scale. Some may turn out to need separate scales. Worth checking once we have data.
