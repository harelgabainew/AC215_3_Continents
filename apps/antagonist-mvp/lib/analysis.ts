export type Verdict =
  | 'Supported'
  | 'Refuted'
  | 'Context-dependent'
  | 'Insufficient evidence'
  | 'Opinion';
export type Evidence = {
  id: string;
  provider: string;
  metric: string;
  title: string;
  unit: string;
  values: [number, number];
  periods: [string, string];
  geography: string;
  population: string;
  interpretation: string;
};
export type Claim = {
  id: string;
  text: string;
  segments: string[];
  type: string;
  verdict: Verdict;
  reason: string;
  evidenceIds: string[];
  excluded: boolean;
};
export type Segment = { id: string; author: string; text: string };
export type Analysis = {
  question: string;
  sourceUrl: string;
  segments: Segment[];
  claims: Claim[];
  evidence: Evidence[];
  createdAt: string;
  mode: 'illustrative-demo';
};
export const demoQuestion =
  'Did household economic conditions improve from 2023 to 2024?';
export const demoText =
  'Alex: U.S. unemployment increased from 2023 to 2024.\n\nSam: U.S. unemployment decreased from 2023 to 2024.\n\nJordan: Household income increased from 2023 to 2024.\n\nCasey: Federal grants caused unemployment to fall.\n\nAlex: This policy is unfair.\n\nTaylor: U.S. unemployment increased from 2023 to 2024.';
export const evidenceCatalog: Evidence[] = [
  {
    id: 'E1',
    provider: 'FRED',
    metric: 'UNRATE',
    title: 'Unemployment rate',
    unit: '%',
    values: [3.6, 4.0],
    periods: ['2023', '2024'],
    geography: 'United States',
    population: 'Civilian labor force',
    interpretation:
      'Annual averages; illustrative fixture, not a retrieved observation.',
  },
  {
    id: 'E2',
    provider: 'U.S. Census',
    metric: 'DEMO_INCOME_NOMINAL',
    title: 'Household income · nominal',
    unit: 'USD',
    values: [80000, 84000],
    periods: ['2023', '2024'],
    geography: 'United States',
    population: 'Illustrative households',
    interpretation:
      'Current dollars. Synthetic values for demonstrating a definition mismatch.',
  },
  {
    id: 'E3',
    provider: 'U.S. Census',
    metric: 'DEMO_INCOME_REAL',
    title: 'Household income · real',
    unit: '2023 USD',
    values: [80000, 79200],
    periods: ['2023', '2024'],
    geography: 'United States',
    population: 'Illustrative households',
    interpretation:
      'Constant 2023 dollars. Synthetic values; no inflation series was retrieved.',
  },
];
export function normalize(text: string) {
  return text
    .toLowerCase()
    .replace(/[.!?,]+$/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}
export function evaluate(
  text: string,
): Pick<Claim, 'type' | 'verdict' | 'reason' | 'evidenceIds'> {
  const key = normalize(text);
  if (key === 'u.s. unemployment increased from 2023 to 2024')
    return {
      type: 'Quantitative',
      verdict: 'Supported',
      reason:
        'In the demo fixture, unemployment rises from 3.6% to 4.0%. The increase is 0.4 percentage points.',
      evidenceIds: ['E1'],
    };
  if (key === 'u.s. unemployment decreased from 2023 to 2024')
    return {
      type: 'Quantitative',
      verdict: 'Refuted',
      reason:
        'The demo fixture moves in the opposite direction: 4.0% is greater than 3.6%.',
      evidenceIds: ['E1'],
    };
  if (key === 'household income increased from 2023 to 2024')
    return {
      type: 'Definition missing',
      verdict: 'Context-dependent',
      reason:
        'The illustrative nominal measure rises by 5%, while real income falls by 1%. Specify current or constant dollars.',
      evidenceIds: ['E2', 'E3'],
    };
  if (/^(this policy is unfair|i (think|believe|prefer)\b)/.test(key))
    return {
      type: 'Opinion / value judgment',
      verdict: 'Opinion',
      reason:
        'This expresses a preference or judgment. No factual verdict is assigned.',
      evidenceIds: [],
    };
  return {
    type: /caused|because|led to/.test(key) ? 'Causal claim' : 'Needs review',
    verdict: 'Insufficient evidence',
    reason: /caused|because|led to/.test(key)
      ? 'A comparison cannot establish causation. No causal evidence is available in this demo.'
      : 'No matching evidence fixture. This prototype does not retrieve or verify arbitrary claims; clarify the metric, geography and period for a future live analysis.',
    evidenceIds: [],
  };
}
export function analyze(text: string, question = '', sourceUrl = ''): Analysis {
  if (!text.trim() || text.length > 15000)
    throw new Error('Enter between 1 and 15,000 characters.');
  const segments: Segment[] = text
    .split(/\n+/)
    .map((t) => t.trim())
    .filter(Boolean)
    .map((line, i) => {
      const m = line.match(/^([^:]{1,40}):\s*(.*)$/);
      return {
        id: `S${i + 1}`,
        author: m ? m[1] : 'Contributor',
        text: m ? m[2] : line,
      };
    });
  const claims: Claim[] = [];
  for (const s of segments) {
    // Conservative sentence/clause splitting preserves decimals and abbreviations such as U.S.
    const parts = s.text
      .split(/(?<=[.!?])\s+(?=[A-Z])|\s+(?:but|and also)\s+/)
      .map((t) => t.trim())
      .filter(Boolean);
    for (const part of parts) {
      const existing = claims.find(
        (c) => normalize(c.text) === normalize(part),
      );
      if (existing) {
        if (!existing.segments.includes(s.id)) existing.segments.push(s.id);
      } else
        claims.push({
          id: `C${claims.length + 1}`,
          text: part,
          segments: [s.id],
          excluded: false,
          ...evaluate(part),
        });
    }
  }
  return {
    question:
      question.trim() ||
      'What does the evidence establish about this discussion?',
    sourceUrl,
    segments,
    claims,
    evidence: evidenceCatalog.filter((e) =>
      claims.some((c) => c.evidenceIds.includes(e.id)),
    ),
    createdAt: new Date().toISOString(),
    mode: 'illustrative-demo',
  };
}
export function revise(analysis: Analysis, id: string, text: string): Analysis {
  if (!text.trim()) throw new Error('A claim cannot be empty.');
  const claims = analysis.claims.map((c) =>
    c.id === id ? { ...c, text: text.trim(), ...evaluate(text) } : c,
  );
  return {
    ...analysis,
    claims,
    evidence: evidenceCatalog.filter((e) =>
      claims.some((c) => c.evidenceIds.includes(e.id)),
    ),
  };
}
export function calculation(e: Evidence) {
  const [a, b] = e.values;
  return {
    difference: Number((b - a).toFixed(4)),
    percentChange:
      a === 0 ? null : Number((((b - a) / Math.abs(a)) * 100).toFixed(4)),
    expression: `(${b} − ${a}) / |${a}| × 100`,
    unit: e.unit === '%' ? 'percentage points' : e.unit,
    evidenceIds: [e.id],
  };
}
export function evidencePool(a: Analysis) {
  return a.evidence.filter((e) =>
    a.claims.some((c) => !c.excluded && c.evidenceIds.includes(e.id)),
  );
}
export function graph(a: Analysis) {
  const nodes = [
    { id: 'P1', type: 'proposition', label: a.question },
    ...a.segments.map((s) => ({ id: s.id, type: 'segment', label: s.text })),
    ...a.claims.map((c) => ({
      id: c.id,
      type: 'claim',
      label: c.text,
      excluded: c.excluded,
    })),
    ...a.evidence.flatMap((e) => [
      { id: e.id, type: 'evidence', label: e.title },
      {
        id: `K-${e.id}`,
        type: 'calculation',
        label: calculation(e).expression,
      },
    ]),
  ];
  const edges = a.claims.flatMap((c) => [
    ...c.segments.map((id) => ({
      from: c.id,
      to: id,
      relation: 'extracted_from',
    })),
    { from: c.id, to: 'P1', relation: 'related_to' },
    ...c.evidenceIds.map((id) => ({
      from: id,
      to: c.id,
      relation:
        c.verdict === 'Supported'
          ? 'supports'
          : c.verdict === 'Refuted'
            ? 'refutes'
            : 'contextualizes',
    })),
  ]);
  return {
    nodes,
    edges: [
      ...edges,
      ...a.evidence.map((e) => ({
        from: `K-${e.id}`,
        to: e.id,
        relation: 'calculated_from',
      })),
    ],
  };
}
export function cases(a: Analysis) {
  const pool = evidencePool(a);
  const ids = pool.map((e) => e.id);
  const isExample = a.question === demoQuestion;
  return {
    sharedEvidenceIds: ids,
    support: {
      evidenceIds: [...ids],
      points:
        isExample && ids.includes('E2')
          ? [
              {
                text: 'Nominal household income rises by 5% in the illustrative data, supporting improvement in dollar income.',
                ids: ['E2'],
              },
            ]
          : [],
      caveat: isExample
        ? 'Higher dollar income does not by itself establish greater purchasing power.'
        : 'This custom question has no scripted supporting case. Inspect the individual claims before drawing a conclusion.',
    },
    refute: {
      evidenceIds: [...ids],
      points: isExample
        ? [
            ...(ids.includes('E1')
              ? [
                  {
                    text: 'Unemployment increases by 0.4 percentage points in the fixture, a counterpoint to broad improvement.',
                    ids: ['E1'],
                  },
                ]
              : []),
            ...(ids.includes('E3')
              ? [
                  {
                    text: 'Real household income falls by 1% in the fixture, challenging the purchasing-power interpretation.',
                    ids: ['E3'],
                  },
                ]
              : []),
          ]
        : [],
      caveat: isExample
        ? 'These indicators do not measure every aspect of household wellbeing.'
        : 'This custom question has no scripted opposing case. No position is manufactured from unrelated evidence.',
    },
  };
}
export const verdictClass = (v: Verdict) =>
  v === 'Supported'
    ? 'supported'
    : v === 'Refuted'
      ? 'refuted'
      : v === 'Context-dependent'
        ? 'context'
        : v === 'Opinion'
          ? 'opinion'
          : 'insufficient';
