import assert from 'node:assert/strict';
import test from 'node:test';
import {
  evidenceSummary,
  groupDigits,
  periodLabel,
  verdictSentence,
} from '../features/evidence/evidence-summary.ts';
import { observation, receipt } from './live-fixtures.mjs';

const changeCheck = {
  kind: 'change',
  left: {
    series: ['UNRATE'],
    transform: 'level',
    magnitude: false,
    daily: null,
  },
  right: null,
  periods: ['2024-05', '2024-06'],
  operator: 'more',
  quantity: '1',
  measure: 'percent',
  scale: '1',
  direction: 1,
};

test('digit grouping keeps every digit and the sign', () => {
  assert.equal(groupDigits('13812.8'), '13,812.8');
  assert.equal(
    groupDigits('12345678901234567890.123456789'),
    '12,345,678,901,234,567,890.123456789',
  );
  assert.equal(groupDigits('-1563.6'), '-1,563.6');
  assert.equal(groupDigits('0.000000'), '0.000000');
});

test('period labels follow the series frequency', () => {
  assert.equal(periodLabel('2020-03-01', 'Monthly'), 'Mar 2020');
  assert.equal(periodLabel('2020-04-01', 'Quarterly'), 'Q2 2020');
  assert.equal(periodLabel('2020-01-01', 'Annual'), '2020');
  assert.equal(periodLabel('2020-03-06', 'Daily'), '2020-03-06');
});

test('two observations of one series give a plain reading; the change only for change checks', () => {
  const plain = receipt();
  const summary = evidenceSummary(plain.claim_results[0]);
  assert.equal(summary.title, 'Unemployment rate');
  assert.equal(summary.units, 'Percent');
  assert.deepEqual(
    summary.points.map((p) => [p.label, p.value]),
    [
      ['May 2024', '3.9'],
      ['Jun 2024', '4.1'],
    ],
  );
  assert.equal(summary.change, null, 'a dated comparison has no change line');

  const change = receipt();
  change.claim_results[0].claim.verification_check = changeCheck;
  change.claim_results[0].calculation.result = '5.128205';
  change.claim_results[0].calculation.unit = 'percent change';
  assert.equal(evidenceSummary(change.claim_results[0]).change, '+5.13%');
  change.claim_results[0].calculation.result = '-11.319935';
  assert.equal(evidenceSummary(change.claim_results[0]).change, '−11.32%');

  const both = receipt();
  both.claim_results[0].claim.verification_check = {
    ...changeCheck,
    measure: 'percent_or_pp',
  };
  assert.equal(
    evidenceSummary(both.claim_results[0]).change,
    null,
    'several readings are not reduced to one number',
  );
});

test('other shapes fall back to the full evidence', () => {
  const twoSeries = receipt();
  twoSeries.claim_results[0].observations[1].series_id = 'DGS2';
  assert.equal(evidenceSummary(twoSeries.claim_results[0]), null);
  const missing = receipt({
    observations: [observation({ value: null }), observation()],
  });
  assert.equal(evidenceSummary(missing.claim_results[0]), null);
  const three = receipt({
    observations: [observation(), observation(), observation()],
  });
  assert.equal(evidenceSummary(three.claim_results[0]), null);
});

test('plain verdict sentences only for decided, calculated checks', () => {
  assert.equal(
    verdictSentence(receipt().claim_results[0]),
    'The published data confirms this claim.',
  );
  assert.equal(
    verdictSentence(receipt({ verdict: 'REFUTED' }).claim_results[0]),
    'The published data contradicts this claim.',
  );
  assert.equal(
    verdictSentence(
      receipt({ eligibility: 'ambiguous', verdict: null, calculation: null })
        .claim_results[0],
    ),
    null,
  );
});
