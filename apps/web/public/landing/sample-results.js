const unemploymentEvidence = {
  series: 'UNRATE',
  name: 'Unemployment Rate',
  units: 'Percent, seasonally adjusted',
  observations: [
    { date: '2020-05-01', value: 13.2 },
    { date: '2020-06-01', value: 11.0 },
  ],
  change: '−2.2',
  changeUnit: 'percentage points',
};

// Curated from saved live results documented in apps/web/README.md.
export const sampleResults = {
  claim: {
    title: 'Consumer spending and industrial production',
    summary: '2 factual checks supported',
    savedOn: '2026-12-01',
    listLabel: 'Extracted statements',
    sources: {
      argument: {
        label: 'Original argument',
        text: 'Personal consumption expenditures fell by more than 10 percent from March 2020 to April 2020; therefore, industrial production fell from March 2020 to April 2020.',
      },
    },
    entries: [
      {
        id: 'spending',
        label: 'Consumer spending',
        source: 'argument',
        excerpt:
          'Personal consumption expenditures fell by more than 10 percent from March 2020 to April 2020',
        title: 'Consumer spending fell by more than 10%',
        status: 'Supported',
        evidence: {
          series: 'PCE',
          name: 'Personal Consumption Expenditures',
          units: 'Billions of dollars, seasonally adjusted annual rate',
          observations: [
            { date: '2020-03-01', value: 13812.8 },
            { date: '2020-04-01', value: 12249.2 },
          ],
          change: '−11.32%',
          changeUnit: 'percent change',
          relative: true,
        },
      },
      {
        id: 'production',
        label: 'Industrial production',
        source: 'argument',
        excerpt: 'industrial production fell from March 2020 to April 2020',
        title: 'Industrial production fell',
        status: 'Supported',
        evidence: {
          series: 'INDPRO',
          name: 'Industrial Production Index',
          units: 'Index 2017 = 100, seasonally adjusted',
          observations: [
            { date: '2020-03-01', value: 96.392 },
            { date: '2020-04-01', value: 83.6378 },
          ],
          change: '−12.7542',
          changeUnit: 'index points',
        },
      },
    ],
    statisticalContext: {
      text: 'Both factual checks passed, allowing the app to attach a historical regression for the link. The fitted model retained monthly consumer spending growth as a predictor of monthly industrial production growth.',
      window: 'August 2000 to October 2026',
      observations: '315 months',
      lags: '2 months',
    },
    reportLabel: 'Assessment',
    reports: [
      {
        title: 'Both declines are supported',
        text: 'From March to April 2020, consumer spending fell by 11.32% and industrial production fell by 12.7542 index points.',
        citations: ['spending', 'production'],
      },
      {
        title: 'The inference remains unassessed',
        text: 'The author links the two declines with “therefore”. The historical model estimated a negative long-run association between their monthly growth rates with its other inputs held fixed.',
        citations: ['statistical-context'],
      },
    ],
  },
  discussion: {
    title: 'Prices and unemployment',
    summary: 'May–June 2020 · 2 featured contributions',
    savedOn: '2026-11-21',
    listLabel: 'Featured contributions',
    sources: {
      post: {
        label: 'Original post',
        text: 'CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020; therefore, UNRATE fell from May 2020 to June 2020.',
      },
      b: {
        label: 'Participant B',
        text: 'In the United States, UNRATE increased from May 2020 to June 2020.',
      },
    },
    entries: [
      {
        id: 'post-unemployment',
        label: 'Unemployment',
        pickerLabel: 'Original post',
        source: 'post',
        excerpt: 'UNRATE fell from May 2020 to June 2020',
        title: 'Unemployment fell',
        status: 'Supported',
        evidence: unemploymentEvidence,
      },
      {
        id: 'participant-b',
        label: 'Contradicting reply',
        source: 'b',
        excerpt: 'UNRATE increased from May 2020 to June 2020',
        title: 'Unemployment increased',
        status: 'Refuted',
        evidence: unemploymentEvidence,
      },
      {
        id: 'post-prices',
        label: 'Consumer prices',
        pickerEntryId: 'post-unemployment',
        source: 'post',
        excerpt:
          'CPIAUCSL increased by more than 0.4 percent from May 2020 to June 2020',
        title: 'Consumer prices rose by more than 0.4%',
        status: 'Supported',
        evidence: {
          series: 'CPIAUCSL',
          name: 'Consumer Price Index',
          units: 'Index 1982–1984 = 100, seasonally adjusted',
          observations: [
            { date: '2020-05-01', value: 255.802 },
            { date: '2020-06-01', value: 257.042 },
          ],
          change: '+0.48%',
          changeUnit: 'percent change',
          relative: true,
        },
      },
    ],
    reportLabel: 'Perspectives',
    reports: [
      {
        role: 'support',
        title: 'Supporting case',
        text: 'The data confirms both reported changes.',
        citations: ['post-prices', 'post-unemployment'],
      },
      {
        role: 'oppose',
        title: 'Opposing case',
        quote: '“Does that establish a causal link?”',
        text: 'The post uses “therefore” to link the price rise and the fall in unemployment.',
      },
      {
        role: 'arbiter',
        title: 'Arbiter assessment',
        text: 'Unemployment fell from 13.2% to 11.0%, refuting the reply. The post’s causal inference remains unassessed.',
        citations: ['participant-b'],
      },
    ],
  },
};
