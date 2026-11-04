"""Export executable contract facts and reviewed domain readings to the prompt.

No parser prediction, fixture, label or numerical observation enters this module.
Prose explains existing behavior; source hashes make that interpretation auditable.
"""
import ast
import hashlib
import json
from bootstrap import ROOT
from antagonist_contracts import ClaimSpec, VerificationCheck
from antagonist_ml.inference.grounding import OPERATORS

SOURCES = ['packages/contracts/src/antagonist_contracts/models.py',
    'ml/src/antagonist_ml/inference/grounding.py',
    'ml/src/antagonist_ml/inference/composition.py',
    'ml/src/antagonist_ml/inference/check_periods.py',
    'ml/src/antagonist_ml/inference/time_resolution.py',
    'configs/metric_phrases.json', 'configs/catalog.yaml', 'configs/fred_catalog.json',
    'services/api/src/antagonist_api/verification/compositional_verifier.py']


def reference():
    path = ROOT / 'ml/src/antagonist_ml/inference/check_periods.py'
    tree = ast.parse(path.read_text(encoding='utf-8'))
    operators = next(ast.literal_eval(node.value) for node in ast.walk(tree)
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'expected' for t in node.targets))
    return {
        'check_schema': VerificationCheck.model_json_schema(),
        'claim_schema': ClaimSpec.model_json_schema(),
        'operators_by_kind': {k: sorted(v) for k, v in operators.items()},
        'reviewed_direction_words': OPERATORS,
        'interpretation_guide': {
            'compare': 'One metric, two periods. periods[0] is reference; periods[1] is target. higher/lower describes target versus reference.',
            'cross': 'Two metrics, one period. higher/lower describes left versus right.',
            'value': 'One metric, one period, one threshold or reported value.',
            'change': 'One metric, ordered baseline and target; quantity is positive magnitude, direction is +1/-1. percent differs from percentage points.',
            'transform': 'level uses published values. yoy computes a year-over-year percentage rate from monthly levels. A published rate already uses level.',
            'magnitude': 'Signed deficit views negate the published balance; magnitude is not a different series.',
            'precision': 'Report source wording as measured/about/equal/gt/lt. Code owns precision. Existing compositional plain amounts use about, except DFEDTARU value uses equal; legacy absolute change can use exact equality. Do not guess a parser route.',
            'boundary': 'Read the claim even if false, future-dated or unsupported by the execution calendar. Eligibility is a separate stage. Never silently repair or drop part of the assertion.'},
        'source_lf_sha256': {name: hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n', b'\n')).hexdigest() for name in SOURCES}}


def relevant_readings(ids):
    rules = json.loads((ROOT / 'configs/metric_phrases.json').read_bytes())
    ids = set(ids)
    # Filter by supplied candidate metadata only, never by labels or parser output.
    return [r for r in rules if set(r['series']) <= ids]
