"""Offline guardrails for generated reports; no provider or golden-data imports."""
from copy import deepcopy
import unittest

from output_contract import (
    VERSION, build_citation_registry, expected_factual_statuses, normalized_status, response_schema,
    validate_output,
)


def mention(mid='post:C1', sid='post', verdict='REFUTED'):
    return {
        'id': mid, 'source_id': sid, 'text': 'UNRATE rose in June 2020',
        'binding_status': 'bound', 'factual_verdict': verdict,
        'execution': {'status': 'verified'},
        'evidence': {'verdict': verdict, 'observations': [
            {'date': '2020-05-01', 'value': '13.2', 'units': 'Percent'},
            {'date': '2020-06-01', 'value': '11', 'units': 'Percent'}],
            'calculation': {'result': '-2.2', 'unit': 'percentage points'}}}


def record():
    return {
        'schema_version': 'discussion-record-v1', 'case_id': 'SYNTHETIC-TEST',
        'record_id': 'a' * 64,
        'main_target': {'source_id': 'post', 'author': 'Root',
                        'text': 'UNRATE rose in June 2020; therefore the employment problem was solved.'},
        'time_context': {'reference_date': '2026-11-19', 'time_zone': 'UTC'},
        'sources': [
            {'source_id': 'post', 'author': 'Root', 'text': 'UNRATE rose in June 2020; therefore the employment problem was solved.',
             'reply_to': None, 'classification': {'status': 'complete', 'stance': 'supports'},
             'mentions': [mention()], 'relationships': [], 'engine_only_statements': [],
             'verification_status': 'completed', 'error': None},
            {'source_id': 'c1', 'author': 'Reply', 'text': 'I prefer lower unemployment.',
             'reply_to': 'post', 'classification': {'status': 'partial', 'stance': 'neutral'},
             'mentions': [{'id': 'c1:C1', 'source_id': 'c1', 'text': 'I prefer lower unemployment',
                           'binding_status': 'bound', 'factual_verdict': None,
                           'execution': {'status': 'skipped'}, 'evidence': None}],
             'relationships': [], 'engine_only_statements': [], 'verification_status': 'completed', 'error': None},
            {'source_id': 'c2', 'author': 'Reaction', 'text': '\U0001f914', 'reply_to': 'post',
             'classification': {'status': 'partial', 'stance': 'unclear'}, 'mentions': [],
             'relationships': [], 'engine_only_statements': [], 'verification_status': 'not_submitted', 'error': None},
        ], 'limitations': ['Synthetic fixture, not real-provider evidence.']}


def narrative(text='The source contributes a position with explicit limitations.', refs=None, mentions=None):
    return {'text': text, 'citation_ids': ['source:' + sid for sid in (refs or ['post'])]
            + ['mention:' + mid for mid in (mentions or [])]}


def valid_output(item=None, role='arbiter'):
    item = item or record()
    return {
        'schema_version': VERSION, 'record_id': item['record_id'], 'role': role,
        'main_target': item['main_target']['text'],
        'overview': narrative('The discussion contains a claim, a preference and an uncertain reaction.',
                              [s['source_id'] for s in item['sources']]),
        'contributions': {
            source['source_id']: {
             'summary': narrative(source['text'], [source['source_id']]),
             'assessment': narrative('The contribution is retained and its limitations remain visible.', [source['source_id']])}
            for source in item['sources']},
        'case_points': [narrative('A preference and a numerical claim require different assessment.', ['post', 'c1'])],
        'limitations': [narrative('The broad recovery conclusion requires explicit criteria.', ['post'])],
        'assessment': {'kind': 'mixed', 'conclusion': narrative('The numerical premise is refuted while the broader conclusion remains unestablished.', ['post'], ['post:C1'])}}


class ReportShapeTests(unittest.TestCase):
    def setUp(self):
        self.record = record()
        self.output = valid_output(self.record)

    def reject(self, output=None, item=None):
        with self.assertRaises(ValueError):
            validate_output(item or self.record, output or self.output, 'arbiter')

    def test_all_roles_accept_full_source_coverage_without_requiring_a_winner(self):
        for role in ('supporting', 'opposing', 'arbiter'):
            with self.subTest(role=role):
                result = validate_output(self.record, valid_output(self.record, role), role)
                self.assertEqual(result['source_coverage'], {'expected': 3, 'represented': 3})
                self.assertEqual(result['mention_statuses_checked'], 2)
                self.assertTrue(result['semantic_review_required'])

    def test_no_mutation_of_record_or_output(self):
        before = deepcopy((self.record, self.output))
        validate_output(self.record, self.output, 'arbiter')
        self.assertEqual(before, (self.record, self.output))

    def test_missing_zero_claim_reaction_is_rejected(self):
        del self.output['contributions']['c2']
        self.reject()

    def test_extra_or_replaced_source_identity_rejected(self):
        for replace in (False, True):
            output = deepcopy(self.output)
            output['contributions']['invented'] = deepcopy(output['contributions']['post'])
            if replace:
                del output['contributions']['post']
            self.reject(output)

    def test_list_shaped_contributions_are_no_longer_accepted(self):
        self.output['contributions'] = list(self.output['contributions'].values())
        self.reject()

    def test_reordered_contributions_match_by_id_without_mutating_raw_order(self):
        self.output['contributions'] = dict(reversed(list(self.output['contributions'].items())))
        before = deepcopy(self.output)
        result = validate_output(self.record, self.output, 'arbiter')
        self.assertTrue(result['valid'])
        self.assertIn('source_id_coverage', result['checks'])
        self.assertEqual(self.output, before)
        self.assertEqual(list(self.output['contributions']), ['c2', 'c1', 'post'])

    def test_wrong_owner_or_generated_fact_metadata_rejected_after_reordering(self):
        for error in ('owner', 'status', 'stance', 'author'):
            output = deepcopy(self.output)
            output['contributions'] = dict(reversed(list(output['contributions'].items())))
            post = output['contributions']['post']
            if error == 'owner':
                post['summary']['citation_ids'] = ['source:c1']
            elif error == 'status':
                post['factual_statuses'] = [{'mention_id': 'post:C1', 'status': 'supported'}]
            elif error == 'author':
                post['author'] = 'Invented author'
            else:
                post['expressed_position'] = 'refutes'
            self.reject(output)

    def test_earlier_version_outputs_are_not_retroactively_accepted(self):
        for version in ('discussion-report-v1', 'discussion-report-v2'):
            self.output['schema_version'] = version
            self.reject()

    def test_wrong_or_reduced_main_target_rejected(self):
        self.output['main_target'] = 'UNRATE rose in June 2020'
        self.reject()

    def test_wrong_record_role_or_schema_rejected(self):
        for field, value in (('record_id', 'b' * 64), ('role', 'supporting'), ('schema_version', 'other')):
            output = deepcopy(self.output)
            output[field] = value
            self.reject(output)

    def test_unknown_top_or_nested_fields_rejected(self):
        for target in (self.output, self.output['contributions']['post'], self.output['overview'], self.output['assessment']):
            target['unexpected'] = 'value'
            self.reject()
            del target['unexpected']

    def test_boolean_or_number_is_not_a_string(self):
        for value in (True, False, 0, 11.0, None, []):
            output = deepcopy(self.output)
            output['overview']['text'] = value
            self.reject(output)

    def test_empty_and_overlong_text_rejected(self):
        for value in ('', ' \n ', 'x' * 2401):
            output = deepcopy(self.output)
            output['overview']['text'] = value
            self.reject(output)

    def test_bad_list_types_and_excessive_case_points_rejected(self):
        output = deepcopy(self.output)
        output['case_points'] = {}
        self.reject(output)
        output['case_points'] = [narrative()] * 13
        self.reject(output)

    def test_required_limitation_cannot_be_deleted(self):
        self.output['limitations'] = []
        self.reject()

    def test_binary_whole_post_truth_enum_is_not_part_of_schema(self):
        self.output['assessment']['kind'] = 'SUPPORTED'
        self.reject()

    def test_normative_opinion_without_fact_result_is_permitted(self):
        item = record()
        item['sources'] = [item['sources'][1]]
        item['main_target'] = {k: item['sources'][0][k] for k in ('source_id', 'author', 'text')}
        item['sources'][0]['reply_to'] = None
        output = valid_output(item)
        output['overview'] = narrative('The source expresses a preference.', ['c1'])
        output['case_points'] = []
        output['limitations'] = [narrative('Numerical evidence cannot settle a preference.', ['c1'])]
        output['assessment'] = {'kind': 'normative', 'conclusion': narrative('The preferred policy depends on values and trade-offs.', ['c1'])}
        self.assertTrue(validate_output(item, output, 'arbiter')['valid'])

    def test_all_unavailable_or_zero_claim_sources_are_still_represented(self):
        item = record()
        for source in item['sources']:
            source['classification'] = {'status': 'unavailable', 'stance': None}
            source['mentions'] = []
        output = valid_output(item)
        output['assessment']['conclusion']['citation_ids'] = ['source:post']
        result = validate_output(item, output, 'arbiter')
        self.assertEqual(result['mention_statuses_checked'], 0)
        self.assertEqual(result['source_coverage']['represented'], 3)


class SourceAndEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.record = record()
        self.output = valid_output(self.record)

    def reject(self, output=None):
        with self.assertRaises(ValueError):
            validate_output(self.record, output or self.output, 'arbiter')

    def test_generated_stance_rejected_even_if_it_matches_record(self):
        self.output['contributions']['post']['expressed_position'] = 'supports'
        self.reject()

    def test_changed_omitted_or_invented_factual_status_rejected(self):
        for value in ([{'mention_id': 'post:C1', 'status': 'supported'}], [],
                      [{'mention_id': 'c1:C1', 'status': 'not_checked'}]):
            output = deepcopy(self.output)
            output['contributions']['post']['factual_statuses'] = value
            self.reject(output)

    def test_record_cannot_have_duplicate_source_or_mention_ids(self):
        self.record['sources'][2]['source_id'] = 'c1'
        self.reject()
        self.record = record()
        self.record['sources'][1]['mentions'][0]['id'] = 'post:C1'
        self.reject()

    def test_bad_mention_ownership_rejected(self):
        self.record['sources'][0]['mentions'][0]['source_id'] = 'c1'
        self.reject()

    def test_missing_and_unknown_narrative_refs_rejected(self):
        for refs in ([], ['missing'], ['source:post', 'source:post'], ['post']):
            output = deepcopy(self.output)
            output['overview']['citation_ids'] = refs
            self.reject(output)

    def test_unknown_or_duplicated_mention_reference_rejected(self):
        for refs in (['mention:bad:C1'], ['mention:post:C1', 'mention:post:C1']):
            output = deepcopy(self.output)
            output['assessment']['conclusion']['citation_ids'] = refs
            self.reject(output)

    def test_contribution_cannot_borrow_another_authors_source(self):
        self.output['contributions']['c1']['assessment']['citation_ids'] = ['source:post']
        self.reject()

    def test_contribution_cannot_borrow_another_authors_mention(self):
        self.output['contributions']['c1']['assessment']['citation_ids'] = ['mention:post:C1']
        self.reject()

    def test_mention_citation_is_self_contained_in_global_prose(self):
        self.output['overview'] = {'text': 'The checked rate was 11%.', 'citation_ids': ['mention:post:C1']}
        self.assertTrue(validate_output(self.record, self.output, 'arbiter')['valid'])

    def test_numerical_prose_requires_explicit_evidence_reference(self):
        self.output['overview'] = narrative('UNRATE was 13.2% and then 11%.', ['post'])
        self.reject()
        self.output['overview']['citation_ids'].append('mention:post:C1')
        self.assertTrue(validate_output(self.record, self.output, 'arbiter')['valid'])

    def test_equivalent_decimal_formatting_is_allowed(self):
        self.output['overview'] = narrative('UNRATE was 13.20% and then 11.0%.', ['post'], ['post:C1'])
        self.assertTrue(validate_output(self.record, self.output, 'arbiter')['valid'])

    def test_generated_rounding_or_new_calculation_is_rejected(self):
        for prose in ('The first rate was 13%.', 'The change was 2.3 percentage points.', 'The result is 100% certain.'):
            output = deepcopy(self.output)
            output['overview'] = narrative(prose, ['post'], ['post:C1'])
            self.reject(output)

    def test_author_ids_and_provenance_metadata_do_not_authorize_numbers(self):
        self.record['sources'][0]['author'] = 'Author 999'
        self.record['sources'][0]['mentions'][0]['evidence']['selected_series'] = {'score': 888}
        for number in ('999', '888'):
            output = deepcopy(self.output)
            output['overview'] = narrative('The rate was ' + number + '%.', ['post'], ['post:C1'])
            self.reject(output)

    def test_numbers_from_uncited_other_sources_cannot_be_used(self):
        self.record['sources'][1]['text'] += ' My target is 4%.'
        self.output['overview'] = narrative('The target is 4%.', ['post'])
        self.reject()

    def test_urls_links_and_bare_domains_are_rejected(self):
        for prose in ('See https://fred.stlouisfed.org.', 'See www.example.com.',
                      'See example.org for proof.', 'See example.ai for proof.',
                      'See evidence.invalid for proof.', 'See [evidence](../elsewhere).'):
            output = deepcopy(self.output)
            output['overview']['text'] = prose
            self.reject(output)

    def test_source_ids_are_not_mistaken_for_numeric_claims(self):
        self.output['overview'] = narrative('The source post and c1 express different points.', ['post', 'c1'])
        self.assertTrue(validate_output(self.record, self.output, 'arbiter')['valid'])

    def test_uncited_mention_evidence_on_same_source_does_not_authorize_numbers(self):
        second = mention('post:C2')
        second['evidence']['observations'][0]['value'] = '95.1'
        self.record['sources'][0]['mentions'].append(second)
        self.output['overview'] = narrative('The rate was 95.1%.', ['post'], ['post:C1'])
        self.reject()
        self.output['overview']['citation_ids'] = ['mention:post:C2']
        self.assertTrue(validate_output(self.record, self.output, 'arbiter')['valid'])

    def test_mention_text_alone_cannot_invent_numeric_provenance(self):
        self.record['sources'][1]['mentions'][0]['text'] = 'An extracted but ungrounded number 99%.'
        self.output['overview'] = {'text': 'The target was 99%.', 'citation_ids': ['mention:c1:C1']}
        self.reject()

    def test_registry_uses_explicit_ownership_not_mention_id_prefix(self):
        # Opaque IDs may resemble another source; ownership is explicit data.
        self.record['sources'][0]['mentions'][0]['id'] = 'c1:opaque:7'
        self.output['assessment']['conclusion']['citation_ids'] = ['source:post', 'mention:c1:opaque:7']
        self.output['contributions']['post']['assessment'] = {
            'text': 'The measured rate was 11%.', 'citation_ids': ['mention:c1:opaque:7']}
        registry = build_citation_registry(self.record)
        self.assertEqual(registry['mention:c1:opaque:7']['source_id'], 'post')
        self.assertTrue(validate_output(self.record, self.output, 'arbiter')['valid'])
        self.output['contributions']['c1']['assessment']['citation_ids'] = ['mention:c1:opaque:7']
        self.reject()

    def test_registry_retains_zero_claim_sources_and_returns_independent_evidence(self):
        registry = build_citation_registry(self.record)
        self.assertEqual(set(registry), {'source:post', 'mention:post:C1', 'source:c1', 'mention:c1:C1', 'source:c2'})
        self.assertEqual(registry['mention:post:C1']['factual_status'], 'refuted')
        self.assertEqual(registry['mention:c1:C1']['factual_status'], 'not_checked')
        self.assertEqual(registry['source:c2']['text'], '\U0001f914')
        registry['mention:post:C1']['evidence']['observations'][0]['value'] = '999'
        self.assertEqual(self.record['sources'][0]['mentions'][0]['evidence']['observations'][0]['value'], '13.2')

    def test_schema_has_exact_source_keys_and_per_owner_citation_enums(self):
        schema = response_schema('arbiter', self.record)
        contributions = schema['properties']['contributions']
        self.assertFalse(contributions['additionalProperties'])
        self.assertEqual(contributions['required'], ['post', 'c1', 'c2'])
        own = contributions['properties']['c1']['properties']['summary']['properties']['citation_ids']
        self.assertEqual(own['items']['enum'], ['source:c1', 'mention:c1:C1'])
        self.assertTrue(own['uniqueItems'])
        self.assertEqual(set(contributions['properties']['post']['properties']), {'summary', 'assessment'})
        self.assertEqual(schema['properties']['main_target']['enum'], [self.record['main_target']['text']])
        self.assertEqual(schema['properties']['record_id']['enum'], [self.record['record_id']])


class FactualNormalizationTests(unittest.TestCase):
    def test_attached_factual_verdicts_are_normalized(self):
        for verdict, expected in (('SUPPORTED', 'supported'), ('REFUTED', 'refuted'), ('INSUFFICIENT_EVIDENCE', 'insufficient_evidence')):
            self.assertEqual(normalized_status(mention(verdict=verdict)), expected)

    def test_conflicting_or_unbound_evidence_rejected(self):
        item = mention()
        item['factual_verdict'] = 'SUPPORTED'
        with self.assertRaises(ValueError):
            normalized_status(item)
        item = mention()
        item['binding_status'] = 'held_attribution'
        with self.assertRaises(ValueError):
            normalized_status(item)

    def test_orphan_verdict_is_rejected(self):
        item = mention()
        item['evidence'] = None
        with self.assertRaises(ValueError):
            normalized_status(item)

    def test_hold_error_mismatch_and_clarification_are_unresolved(self):
        for binding in ('engine_error', 'unresolved_exact_span_mismatch', 'held_attribution', 'held_endorsement', 'held_low_ownership_confidence'):
            self.assertEqual(normalized_status({'binding_status': binding}), 'unresolved')
        for status in ('needs_clarification', 'provider_error'):
            self.assertEqual(normalized_status({'binding_status': 'bound', 'execution': {'status': status}}), 'unresolved')

    def test_skipped_and_nonrouted_are_not_checked(self):
        for item in ({'binding_status': 'bound', 'execution': {'status': 'skipped'}},
                     {'binding_status': 'not_submitted'}, {}):
            self.assertEqual(normalized_status(item), 'not_checked')

    def test_schema_returns_fresh_independent_objects(self):
        schema = response_schema('arbiter', record())
        schema['properties']['role']['enum'].append('other')
        self.assertEqual(response_schema('arbiter', record())['properties']['role']['enum'], ['arbiter'])

    def test_unknown_role_rejected(self):
        with self.assertRaises(ValueError):
            response_schema('judge', record())


if __name__ == '__main__':
    unittest.main()
