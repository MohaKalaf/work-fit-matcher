# Question Design Rationale

This document explains the design choices behind the survey items in `questions.yaml`. The schema is in `taxonomy.yaml`; the rationale for *which* attributes exist is in `TAXONOMY.md`. This doc covers *how* we ask about them.

## What's in M2

- **95 paired questions** covering all 45 paired attributes:
  - 50 candidate-side items (45 attributes, plus second items on 5 hard-to-measure attributes for triangulation)
  - 45 company-side items (one per attribute)
- **5 candidate-only items** (category ranking, deal-breakers, career stage, two free-text reflections)
- **5 company-only items** (org size, sector, funding type, regulation, role seniority)
- **2 attention checks** (one instructed-response, one consistency-pair)

Total: 105 items, of which a candidate sees ~55 and a company representative sees ~50.

## Design philosophy

A survey isn't just a list of questions — it's a measurement instrument. The same construct, asked differently, gives different answers, and most of those differences come from a small set of well-known biases. The principles below are the ones I've explicitly designed against. Each item in `questions.yaml` carries a `principles:` field listing which apply.

## Principles applied

**1. Single construct per item.** Each question measures one thing. "Do you like fast-paced, high-pressure environments?" is two questions in a trench coat. We split pace and pressure into separate attributes precisely because they don't always co-vary.

**2. Balanced anchors.** Both endpoints of a Likert scale should carry equal-weight, equally-respectable framing. "Not important" vs. "Critically important to me as a person" is unbalanced; the second pulls answers up. Throughout the question bank, low-end anchors are written to be legitimate choices, not consolation prizes. See `mission_alignment_importance_c1` ("a job is a job — pay, conditions, and people matter more than mission") as an example: the low-end answer needs to feel okay to give honestly.

**3. Neutral phrasing.** Avoid leading verbs and loaded words. "How much do you *enjoy* X?" leads. "How much *micromanagement* can you tolerate?" loads. Anchors throughout use neutral verbs like *prefer*, *do better with*, *suits you*.

**4. Behavioural anchors.** When possible, anchor in observable behaviour or specific situations rather than self-perception. "After a workday filled with talking to other people, you usually feel..." (behavioural) gets cleaner data than "Are you an introvert or an extravert?" (identity-laden). About a third of items use this style.

**5. Forced choice for high-clustering attributes.** Some constructs are prone to "everything is important" answers — mission alignment, work-life balance, growth opportunities. Forced-choice phrasing ("Which is closer to true for you?" with two opposing legitimate options) prevents this. Used selectively, not everywhere; overdone, it makes the survey adversarial.

**6. Concrete over abstract.** Where the underlying quantity is concrete, anchor in concrete units. "How many hours of meetings per week still leave you productive?" with explicit hour ranges replaces "how much meeting load can you handle?" — different respondents interpret "moderate" anywhere from 2 to 15 hours/week.

**7. Social desirability awareness.** Some attributes have an obvious "good answer" — high mission alignment, high directness, high ethics-centrality, low after-hours boundary violations. For these, low-end anchors are deliberately written to feel respectable, and the question framing is structured to give honest answers cover. This won't eliminate the bias, but it reduces it.

**8. Acquiescence mitigation.** Some respondents agree with whatever you ask. The strict mitigation is to write half the items in reverse. We don't do this everywhere (it doubles the survey and confuses respondents), but `communication_directness_c2` exists partly as an acquiescence-paired second item, and the consistency-pair attention check (`ac_02`) catches the worst cases.

**9. Read level around grade 7-8.** The survey shouldn't be a literacy test. Sentences are short. Multi-clause logic is avoided. Jargon is avoided.

**10. Variety of form.** Asking 100 questions in the same "How important is X to you?" format produces flat, fatigued data. The bank mixes:
- Standard direct rating (about 40% of items)
- Behavioural ("After a day of X, you tend to feel...")
- Situational ("When X happens, you usually...")
- Forced-choice between two legitimate alternatives
- Reverse-coded variants (selectively)
- Concrete-quantity (hours, percentages, ranked options)

## Triangulation: where two candidate items exist

Five paired attributes get two candidate-side questions because the construct is hard to measure cleanly with one:

- **`pressure_level`** — the brief's flagship attribute. `c1` asks about preference (forced-choice), `c2` asks about a remembered concrete experience. Combined, they help the matching engine distinguish between "I prefer low pressure" and "I have only had low-pressure experiences and would actually thrive in high-pressure" — these look the same in a single item.
- **`role_definition_clarity`** — `c1` is preference, `c2` is reaction to ambiguity at the application stage. Useful because some candidates *say* they want flexibility but *react* to vague job descriptions with anxiety.
- **`communication_directness`** — `c1` measures preference for incoming directness, `c2` for outgoing. The two often diverge.
- **`feedback_directness`** — same split: receiving feedback vs. giving it.
- **`skill_stretch`** — `c1` is a concrete percentage, `c2` is an emotional reaction. Together they fit the peak position more accurately than either alone.

For all five, the second item is *not* an attention check on the first. They're measuring related but distinct sub-aspects, and disagreements between them are informative signal, not error.

## Attention checks

Standard practice is roughly one attention check per 50 items. With ~55 candidate items, two is appropriate.

- **`ac_01`** — instructed response. Catches respondents who aren't reading the items at all. Standard practice.
- **`ac_02`** — consistency pair across `pressure_level_c1` and `pressure_level_c2`. Catches respondents whose answers across the same construct are wildly inconsistent. Threshold ≥3 points apart on a 5-point scale (after reverse-coding where applicable). Note this is *only* an attention-check fail when the two items target the same sub-aspect — for the directness and feedback pairs above, divergence is informative, not noise.

The company side doesn't have attention checks in v1 because the company-side respondent is typically a hiring manager filling out fewer items, and the inattentive-responder problem is less acute. Worth revisiting if company-side data quality turns out to be poor.

## Skip logic

One explicit skip rule: `physical_environment_c1` and `_o1` are skipped if `location_mode` is `fully_remote`. M3 should also handle:
- If a candidate flags an attribute as a deal-breaker, prompt for the boundary inline rather than separately.
- If a candidate selects multiple industries in their preferences, validate that against `industry_domain_specificity`.

Beyond these, no other skip logic is needed in v1 — every item should be asked of every respondent.

## Sequencing (deferred to M3)

The questions in `questions.yaml` are grouped by category for review purposes. The actual survey order should:

- **Distribute attention checks** — not in the first 5 items (people are still warming up) and not adjacent to each other.
- **Mix question forms** — alternate behavioural, forced-choice, and standard items rather than running long blocks of one style. Reduces response-set fatigue.
- **Defer sensitive items.** Free-text reflections on past struggles, ethics-centrality questions, and conflict-engagement items get better answers later in the survey, after the respondent is invested. Position them in the final third.
- **Front-load the engaging stuff.** Behavioural and situational items (which are more interesting to answer) should come early to build engagement.

This is an M3 concern — the survey UI handles it.

## Validation plan (deferred until we have data)

Once survey responses start coming in (real or synthetic), the metrics that matter:

- **Item-level missing-data rate.** Items with high skip rates are confusingly worded.
- **Response distributions.** An item where 95% of respondents pick the same answer is uninformative — either rewrite or drop.
- **Test-retest reliability.** Same respondent, two weeks apart: how stable are the answers? Per attribute. Stable attributes can shorten to one item; unstable ones may need a third.
- **Internal consistency within categories.** Cronbach's α or equivalent. Low α means the attributes within a category are independent (which is fine, but means we can't aggregate them). High α means they're redundant (drop one).
- **Predictive validity.** Eventually, the only thing that matters: do match scores predict actual job satisfaction six months in? This is the question the whole system should be calibrated against.
- **Free-text vs. structured agreement.** Compare each respondent's structured profile to the dimensions surfaced in their `previous_thrived_in` / `previous_struggled_in` reflections. Systematic divergence points to questions that aren't measuring what we think they're measuring.

## Known gaps

- **No company-side reverse-coded or behavioural items.** Company-side respondents tend to be filling out one form for a recruitment they care about, with less room for bias. Worth revisiting if data quality says otherwise.
- **Categorical scales for `location_mode` and `compensation_structure`** still need distance metrics (flagged in M1 too). These aren't a question-design problem but a scoring problem — flagged here for completeness.
- **Cultural calibration.** The anchors are written for a UK/US-English baseline. Anchors around directness, conflict, after-hours norms, and authority all shift across cultures. International deployment needs anchor recalibration.
- **No piloting.** The biggest gap. Best practice is to pilot the survey with 5-10 people and revise items that confuse them. Until that happens, every item in this bank is a hypothesis, not a proven instrument.
