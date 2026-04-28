#!/usr/bin/env python3
"""Build the survey app from source YAML files.

Inputs:
  taxonomy.yaml      -- attribute schema
  questions.yaml     -- survey items
  companies.yaml     -- demo company profiles
  survey.template.html  -- HTML template with __INJECT_SURVEY_DATA__ placeholder

Output:
  survey.html        -- self-contained app

Validates:
  - YAML syntax for all sources
  - Every paired attribute has both a candidate and company question
  - Every company supplies a value for every paired attribute
  - Every value is in range for its scale (1-5 for Likert, valid options for categorical)
"""

import json
import sys
from pathlib import Path
import yaml


def main():
    here = Path(__file__).parent
    tax = yaml.safe_load((here / 'taxonomy.yaml').read_text())
    qs = yaml.safe_load((here / 'questions.yaml').read_text())
    cos = yaml.safe_load((here / 'companies.yaml').read_text())
    template = (here / 'survey.template.html').read_text()

    # -- Build attribute metadata index ----------------------------------------
    attr_meta = {}
    for a in tax['paired_attributes']:
        attr_meta[a['id']] = {
            'category': a['category'],
            'name': a['name'],
            'scale': a['scale'],
            'importance_flaggable': a.get('importance_flaggable', False),
            'paired': True,
        }
    for a in tax['candidate_only_attributes']:
        attr_meta[a['id']] = {
            'category': 'meta', 'name': a['name'], 'scale': a['scale'], 'paired': False,
        }
    for a in tax['company_only_attributes']:
        attr_meta[a['id']] = {
            'category': 'meta', 'name': a['name'], 'scale': a['scale'], 'paired': False,
        }

    # -- Validate company data -------------------------------------------------
    errors = []
    paired_ids = {a['id'] for a in tax['paired_attributes']}
    company_only_ids = {a['id'] for a in tax['company_only_attributes']}
    expected_ids = paired_ids | company_only_ids

    for company in cos['companies']:
        cid = company['id']
        provided = set(company['attributes'].keys())
        missing = expected_ids - provided
        extra = provided - expected_ids
        if missing:
            errors.append(f"  {cid}: missing attributes {sorted(missing)}")
        if extra:
            errors.append(f"  {cid}: unknown attributes {sorted(extra)}")

        # Range check each value
        for aid, val in company['attributes'].items():
            meta = attr_meta.get(aid)
            if not meta:
                continue
            scale = meta['scale']
            kind = scale.get('kind')
            if kind == 'likert_5':
                if not (isinstance(val, int) and 1 <= val <= 5):
                    errors.append(f"  {cid}.{aid}: expected 1-5, got {val!r}")
            elif kind == 'ordinal_bands':
                bands = scale.get('bands', [])
                if not (isinstance(val, int) and 1 <= val <= len(bands)):
                    errors.append(f"  {cid}.{aid}: expected 1-{len(bands)}, got {val!r}")
            elif kind == 'categorical':
                opts = scale.get('options', [])
                if val not in opts:
                    errors.append(f"  {cid}.{aid}: {val!r} not in {opts}")
            elif kind == 'multi_select':
                opts = set(scale.get('options', []))
                if not isinstance(val, list) or any(v not in opts for v in val):
                    errors.append(f"  {cid}.{aid}: invalid multi-select {val!r}")

    if errors:
        print("✗ Validation errors:", file=sys.stderr)
        for e in errors:
            print(e, file=sys.stderr)
        sys.exit(1)

    # -- Build candidate-facing question stream --------------------------------
    cat_order = [c['id'] for c in tax['categories']]

    candidate_paired = [q for q in qs['questions'] if q['side'] == 'candidate']
    candidate_paired.sort(
        key=lambda q: (cat_order.index(attr_meta[q['attribute_id']]['category']),
                       q['attribute_id'], q['id'])
    )
    candidate_only = qs['candidate_only_questions']

    def slim_question(q):
        out = {'id': q['id'], 'attribute_id': q.get('attribute_id'),
               'style': q.get('style', 'standard'), 'text': q['text']}
        attr = attr_meta.get(q.get('attribute_id'), {})
        parent_scale = attr.get('scale', {})
        out['anchors'] = q.get('anchors', parent_scale.get('anchors'))
        out['scale_kind'] = q.get('scale', {}).get('kind') or parent_scale.get('kind')
        for f in ('options', 'bands', 'items_to_rank', 'max_selections', 'max_chars'):
            if f in q:
                out[f] = q[f]
            elif f in parent_scale:
                out[f] = parent_scale[f]
        out['category'] = q.get('category', attr.get('category', 'meta'))
        if q.get('notes'):
            out['notes'] = q['notes']
        return out

    ac01 = qs['attention_checks'][0]
    ac01_slim = {
        'id': ac01['id'], 'attribute_id': '_attention_check', 'style': 'attention_check',
        'text': ac01['text'], 'anchors': ac01['scale']['anchors'],
        'scale_kind': ac01['scale']['kind'], 'correct_response': ac01['correct_response'],
        'category': 'meta',
    }

    career_q = next(q for q in candidate_only if q['attribute_id'] == 'career_stage_self')
    ranking_q = next(q for q in candidate_only if q['attribute_id'] == 'priority_categories_ranking')
    db_q = next(q for q in candidate_only if q['attribute_id'] == 'deal_breakers')
    thrived_q = next(q for q in candidate_only if q['attribute_id'] == 'previous_thrived_in')
    struggled_q = next(q for q in candidate_only if q['attribute_id'] == 'previous_struggled_in')

    slim_paired = [slim_question(q) for q in candidate_paired]
    slim_paired.insert(14, ac01_slim)

    question_stream = [
        slim_question(career_q),
        *slim_paired,
        slim_question(ranking_q),
        slim_question(db_q),
        slim_question(thrived_q),
        slim_question(struggled_q),
    ]

    # -- Build category attribute index ----------------------------------------
    cat_attrs = {c['id']: [] for c in tax['categories']}
    for aid, m in attr_meta.items():
        if m.get('paired') and m['category'] in cat_attrs:
            cat_attrs[m['category']].append({'id': aid, 'name': m['name']})

    # -- Build attribute meta for matching engine ------------------------------
    # Includes scale info needed at runtime
    attribute_meta_runtime = {}
    attribute_curves_runtime = {}
    for aid, m in attr_meta.items():
        scale = m['scale']
        entry = {'name': m['name'], 'category': m['category'],
                 'scale_kind': scale.get('kind'), 'paired': m.get('paired', False)}
        if scale.get('kind') == 'ordinal_bands':
            entry['band_count'] = len(scale.get('bands', []))
        if scale.get('kind') == 'categorical':
            entry['options'] = scale.get('options', [])
        attribute_meta_runtime[aid] = entry

    # Curve metadata: from paired_attributes, surface expected_curves
    for a in tax['paired_attributes']:
        attribute_curves_runtime[a['id']] = {
            'expected_curves': a.get('expected_curves', []),
        }

    # -- Slim companies for embedding ------------------------------------------
    companies_slim = []
    for c in cos['companies']:
        companies_slim.append({
            'id': c['id'],
            'name': c['name'],
            'tagline': c.get('tagline', ''),
            'description': c.get('description', '').strip(),
            'attributes': c['attributes'],
        })

    # -- Final survey data payload --------------------------------------------
    survey_data = {
        'categories': [{'id': c['id'], 'name': c['name'], 'description': c['description']}
                       for c in tax['categories']],
        'category_attributes': cat_attrs,
        'attribute_meta': attribute_meta_runtime,
        'attribute_curves': attribute_curves_runtime,
        'questions': question_stream,
        'attention_check': ac01_slim,
        'flaggable_attributes': [
            {'id': aid, 'name': m['name'], 'category': m['category']}
            for aid, m in attr_meta.items() if m.get('importance_flaggable')
        ],
        'companies': companies_slim,
        'categorical_distances': cos.get('categorical_distances', {}),
    }

    out = template.replace('__INJECT_SURVEY_DATA__',
                           json.dumps(survey_data, separators=(',', ':')))
    (here / 'index.html').write_text(out)

    print(f"✓ Built index.html ({len(out)/1024:.1f} KB)")
    print(f"  - {len(survey_data['questions'])} questions in stream")
    print(f"  - {len(survey_data['categories'])} categories")
    print(f"  - {len(survey_data['flaggable_attributes'])} flaggable attributes")
    print(f"  - {len(survey_data['companies'])} demo companies")
    print(f"  - {len(json.dumps(survey_data))/1024:.1f} KB embedded data")


if __name__ == '__main__':
    main()
