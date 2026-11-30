# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: workflow.spec.mjs >> visual baseline: input, claim review, evidence map, drawer and perspectives
- Location: tests/e2e/workflow.spec.mjs:127:1

# Error details

```
Error: expect(page).toHaveScreenshot(expected) failed

  9458 pixels (ratio 0.01 of all image pixels) are different.

  Snapshot: evidence-drawer.png

Call log:
  - Expect "toHaveScreenshot(evidence-drawer.png)" with timeout 8000ms
    - verifying given screenshot expectation
  - taking page screenshot
    - disabled all CSS animations
  - waiting for fonts to load...
  - fonts loaded
  - 9458 pixels (ratio 0.01 of all image pixels) are different.
  - waiting 100ms before taking screenshot
  - taking page screenshot
    - disabled all CSS animations
  - waiting for fonts to load...
  - fonts loaded
  - captured a stable screenshot
  - 9458 pixels (ratio 0.01 of all image pixels) are different.

```

# Page snapshot

```yaml
- generic [ref=e1]:
  - generic [aria-hidden] [ref=e2]:
    - banner [ref=e3]:
      - generic [ref=e4]: antagonist.
    - main [ref=e5]:
      - heading [level=1] [ref=e8]: What does the evidence say?
      - navigation [ref=e9]:
        - button [ref=e10] [cursor=pointer]:
          - generic [ref=e14]: Your input
        - button [ref=e15] [cursor=pointer]:
          - generic [aria-hidden] [ref=e16]: "2"
          - generic [ref=e17]: Claims & evidence
        - button [ref=e18] [cursor=pointer]:
          - generic [aria-hidden] [ref=e19]: "3"
          - generic [ref=e20]: Perspectives
      - generic [ref=e21]:
        - generic [ref=e22]:
          - tablist [ref=e23]:
            - tab [selected] [ref=e24] [cursor=pointer]: Claim review
            - tab [ref=e25] [cursor=pointer]: Evidence map
          - generic [ref=e26]: 1 claim · 1 included in perspectives
        - tabpanel [ref=e27]:
          - group [ref=e28]:
            - button [pressed] [ref=e29] [cursor=pointer]: All
            - button [ref=e30] [cursor=pointer]: With evidence
            - button [ref=e31] [cursor=pointer]: Unresolved
          - article [ref=e33]:
            - generic [ref=e34]:
              - generic [ref=e35]: C1 / Quantitative
              - generic [ref=e36]:
                - button [ref=e37] [cursor=pointer]: Edit
                - generic [ref=e41] [cursor=pointer]:
                  - checkbox [checked] [ref=e42]
                  - checkbox [checked] [aria-hidden] [ref=e46]
                  - text: Include
            - heading [level=2] [ref=e47]: The U.S. unemployment rate increased from May 2024 to June 2024.
            - generic [ref=e48]:
              - generic [ref=e49]:
                - generic [aria-hidden] [ref=e50]: ✓
                - text: Supported
              - paragraph [ref=e51]: The observed rate rose from 3.9 to 4.1 Percent.
            - button [ref=e53] [cursor=pointer]:
              - generic [ref=e54]:
                - generic [ref=e55]: FRED / Test provider · Live
                - strong [ref=e56]: Unemployment rate
              - generic [ref=e57]:
                - generic [ref=e58]: "2024-05-01: 3.9 Percent → 2024-06-01: 4.1 Percent"
                - generic [ref=e59]: "Change: 0.2 percentage points"
            - group [ref=e62]:
              - generic [ref=e63] [cursor=pointer]: Original comment
      - generic [ref=e66]:
        - button [ref=e67] [cursor=pointer]: Edit input
        - button [ref=e70] [cursor=pointer]: Compare the cases
    - contentinfo [ref=e73]:
      - generic [ref=e74]: Antagonist
  - dialog [ref=e78]:
    - generic [ref=e79]:
      - paragraph [ref=e80]: Evidence & calculation
      - heading "Follow the source." [level=2] [ref=e81]
      - paragraph [ref=e82]: Source observations, the backend calculation and provenance for this claim.
    - article [ref=e84]:
      - generic [ref=e85]:
        - generic [ref=e86]: Claim · live analysis
        - generic [ref=e87]: FRED / Test provider
      - heading "“The U.S. unemployment rate increased from May 2024 to June 2024.”" [level=2] [ref=e88]
      - generic [ref=e89]:
        - generic [ref=e90]:
          - generic [aria-hidden] [ref=e91]: ✓
          - text: Supported
        - paragraph [ref=e92]: The published data confirms this claim.
      - region [ref=e93]:
        - generic [ref=e94]:
          - heading "What the data shows" [level=3] [ref=e95]
          - link "FRED / Test provider ↗" [active] [ref=e96] [cursor=pointer]:
            - /url: https://fred.stlouisfed.org/series/UNRATE
        - paragraph [ref=e97]:
          - strong [ref=e98]: Unemployment rate
          - generic [ref=e99]: UNRATE
        - region "Observation table, scroll horizontally if needed" [ref=e100]:
          - table [ref=e101]:
            - caption [ref=e102]: All returned observations; values are shown as supplied by the source.
            - rowgroup [ref=e103]:
              - row [ref=e104]:
                - columnheader "Date" [ref=e105]
                - columnheader "Value" [ref=e106]
                - columnheader "Units" [ref=e107]
                - columnheader "Source" [ref=e108]
            - rowgroup [ref=e109]:
              - row [ref=e110]:
                - rowheader "2024-05-01" [ref=e111]
                - cell "3.9" [ref=e112]
                - cell "Percent" [ref=e113]
                - cell [ref=e114]:
                  - link "FRED / Test provider ↗" [ref=e115] [cursor=pointer]:
                    - /url: https://fred.stlouisfed.org/series/UNRATE
              - row [ref=e116]:
                - rowheader "2024-06-01" [ref=e117]
                - cell "4.1" [ref=e118]
                - cell "Percent" [ref=e119]
                - cell [ref=e120]:
                  - link "FRED / Test provider ↗" [ref=e121] [cursor=pointer]:
                    - /url: https://fred.stlouisfed.org/series/UNRATE
        - paragraph [ref=e122]:
          - generic [ref=e123]: Percent
      - group [ref=e124]:
        - generic "How it was checked" [ref=e125] [cursor=pointer]
      - group [ref=e126]:
        - generic "Source details" [ref=e127] [cursor=pointer]
      - group [ref=e128]:
        - generic "How the claim was interpreted" [ref=e129] [cursor=pointer]
      - group [ref=e130]:
        - generic "Notes and limitations" [ref=e131] [cursor=pointer]
      - group [ref=e132]:
        - generic "Complete factual receipt" [ref=e133] [cursor=pointer]
      - paragraph [ref=e134]: This product uses the FRED® API but is not endorsed or certified by the Federal Reserve Bank of St. Louis.
    - button "Close" [ref=e135] [cursor=pointer]
```

# Test source

```ts
  41  |     const body = route.request().postDataJSON();
  42  |     submitted.push(body);
  43  |     return route.fulfill({ json: receipt({}, body.text) });
  44  |   });
  45  |   await page
  46  |     .getByText('Reference date for a historical claim', { exact: true })
  47  |     .click();
  48  |   await page.getByLabel('Original claim date (optional)').fill('2024-07-15');
  49  |   const readyBefore = readinessCalls;
  50  |   for (const priorText of ['', 'My previous wording']) {
  51  |     await page.locator('#live-claim').fill(priorText);
  52  |     await page
  53  |       .getByRole('button', { name: 'Load example', exact: true })
  54  |       .click();
  55  |     await expect(page.locator('#live-claim')).toHaveValue(LIVE_EXAMPLE);
  56  |     await expect(page.locator('#live-claim')).toBeFocused();
  57  |   }
  58  |   expect(submitted).toEqual([]);
  59  |   expect(readinessCalls).toBe(readyBefore);
  60  |   await expect(page.getByLabel('Original claim date (optional)')).toHaveValue(
  61  |     '2024-07-15',
  62  |   );
  63  |   await page.locator('#live-claim').fill(REFERENCE_CLAIM);
  64  |   await analyze(page);
  65  |   expect(submitted).toHaveLength(1);
  66  |   expect(submitted[0].text).toBe(REFERENCE_CLAIM);
  67  |   expect(submitted[0].reference_date).toBe('2024-07-15');
  68  | });
  69  | 
  70  | test('historical reference survives rechecking and resolved dates are inspectable', async ({
  71  |   page,
  72  | }) => {
  73  |   const sent = [];
  74  |   await prepare(page);
  75  |   await page.route('**/api/v1/analyze', async (route) => {
  76  |     const body = route.request().postDataJSON();
  77  |     sent.push(body);
  78  |     const response = receipt({}, body.text);
  79  |     response.time_context = {
  80  |       analyzed_at: '2026-10-17T12:00:00Z',
  81  |       reference_date: body.reference_date,
  82  |       time_zone: body.time_zone,
  83  |       reference_source: 'user_supplied',
  84  |       week_starts_on: 'Monday',
  85  |       observation_policy: 'exact_periods',
  86  |     };
  87  |     response.claim_results[0].claim.resolved_periods = [
  88  |       {
  89  |         expression: 'last month',
  90  |         start: '2024-06-01',
  91  |         end: '2024-06-30',
  92  |         granularity: 'month',
  93  |       },
  94  |     ];
  95  |     await route.fulfill({ json: response });
  96  |   });
  97  |   await page
  98  |     .getByText('Reference date for a historical claim', { exact: true })
  99  |     .click();
  100 |   await page.getByLabel('Original claim date (optional)').fill('2024-07-15');
  101 |   await page
  102 |     .getByLabel('Economic claim', { exact: true })
  103 |     .fill('UNRATE rose from May 2024 to last month.');
  104 |   await analyze(page);
  105 |   expect(sent[0].reference_date).toBe('2024-07-15');
  106 |   expect(sent[0].time_zone).toBe('UTC');
  107 |   await page.getByRole('button', { name: /Inspect Unemployment rate/ }).click();
  108 |   await page
  109 |     .getByText('How the claim was interpreted', { exact: true })
  110 |     .click();
  111 |   await expect(
  112 |     page.getByText('last month: 2024-06-01 to 2024-06-30 (month)', {
  113 |       exact: true,
  114 |     }),
  115 |   ).toBeVisible();
  116 |   await page.keyboard.press('Escape');
  117 |   await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  118 |   await page
  119 |     .locator('#live-edit-claim')
  120 |     .fill('UNRATE fell from May 2024 to last month.');
  121 |   await page.getByRole('button', { name: 'Save claim', exact: true }).click();
  122 |   await expect(page.locator('#live-edit-claim')).toBeHidden();
  123 |   expect(sent[1].reference_date).toBe('2024-07-15');
  124 |   expect(sent[1].time_zone).toBe('UTC');
  125 | });
  126 | 
  127 | test('visual baseline: input, claim review, evidence map, drawer and perspectives', async ({
  128 |   page,
  129 | }) => {
  130 |   await prepare(page);
  131 |   await expect(page).toHaveScreenshot('input.png', { fullPage: true });
  132 |   await page.locator('#live-claim').fill(REFERENCE_CLAIM);
  133 |   await analyze(page);
  134 |   await expect(page).toHaveScreenshot('claim-review.png', { fullPage: true });
  135 |   await page.getByRole('tab', { name: 'Evidence map' }).click();
  136 |   await expect(page.getByText('From source to conclusion')).toBeVisible();
  137 |   await expect(page).toHaveScreenshot('evidence-map.png', { fullPage: true });
  138 |   await page.getByRole('tab', { name: 'Claim review' }).click();
  139 |   await page.getByRole('button', { name: /Inspect Unemployment rate/ }).click();
  140 |   await expect(page.getByRole('dialog')).toBeVisible();
> 141 |   await expect(page).toHaveScreenshot('evidence-drawer.png');
      |                      ^ Error: expect(page).toHaveScreenshot(expected) failed
  142 |   await page.keyboard.press('Escape');
  143 |   await expect(page.getByRole('dialog')).toBeHidden();
  144 |   await expect(
  145 |     page.getByRole('button', { name: /Inspect Unemployment rate/ }),
  146 |   ).toBeFocused();
  147 |   await page.getByRole('button', { name: 'Compare the cases' }).click();
  148 |   await expect(page.getByText('Synthesis is not connected yet.')).toBeVisible();
  149 |   await expect(page).toHaveScreenshot('perspectives.png', { fullPage: true });
  150 | });
  151 | 
  152 | test('edit rechecks, preserves original text, and inclusion changes the shared pool', async ({
  153 |   page,
  154 | }) => {
  155 |   await prepare(page, (text) =>
  156 |     receipt(
  157 |       { verdict: text.includes('decreased') ? 'REFUTED' : 'SUPPORTED' },
  158 |       text,
  159 |     ),
  160 |   );
  161 |   const original = await page
  162 |     .getByLabel('Economic claim', { exact: true })
  163 |     .inputValue();
  164 |   await analyze(page);
  165 |   await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  166 |   await expect(page.locator('#live-edit-claim')).toBeFocused();
  167 |   await page
  168 |     .locator('#live-edit-claim')
  169 |     .fill(original.replace('increased', 'decreased'));
  170 |   await expect(
  171 |     page.getByRole('button', { name: 'Compare the cases' }),
  172 |   ).toBeDisabled();
  173 |   await page.getByRole('button', { name: 'Save claim' }).click();
  174 |   await expect(page.locator('.claim-conclusion .verdict')).toHaveText(
  175 |     /Refuted/,
  176 |   );
  177 |   await page.getByText('Original comment', { exact: true }).click();
  178 |   await expect(page.locator('.claim-source')).toContainText(original);
  179 |   await page
  180 |     .getByRole('checkbox', { name: 'Include C1 in perspectives' })
  181 |     .uncheck();
  182 |   await page.getByRole('button', { name: 'Compare the cases' }).click();
  183 |   await expect(page.getByText('0 shared sources')).toBeVisible();
  184 |   await page.getByRole('button', { name: 'Swap sides' }).click();
  185 |   await expect(page.locator('.case-title').first()).toContainText(
  186 |     'Opposing case',
  187 |   );
  188 |   await page.getByRole('button', { name: /Back to claims/ }).click();
  189 |   await expect(page.locator('.claim-conclusion .verdict')).toHaveText(
  190 |     /Refuted/,
  191 |   );
  192 | });
  193 | 
  194 | test('failed edit and cancellation preserve the last verified result', async ({
  195 |   page,
  196 | }) => {
  197 |   await prepare(page);
  198 |   await analyze(page);
  199 |   const original = await page.locator('#live-review-title').innerText();
  200 |   await page.route('**/api/v1/analyze', (route) =>
  201 |     route.fulfill({ status: 503, json: {} }),
  202 |   );
  203 |   await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  204 |   await page.locator('#live-edit-claim').fill('A different unverified claim.');
  205 |   await page.getByRole('button', { name: 'Save claim' }).click();
  206 |   await expect(page.getByRole('alert')).toContainText('has not been verified');
  207 |   await page.getByRole('button', { name: 'Cancel', exact: true }).click();
  208 |   await expect(page.locator('#live-review-title')).toHaveText(original);
  209 |   await expect(page.locator('.claim-conclusion .verdict')).toHaveText(
  210 |     /Supported/,
  211 |   );
  212 |   let release;
  213 |   const pending = new Promise((resolve) => {
  214 |     release = resolve;
  215 |   });
  216 |   await page.route('**/api/v1/analyze', async (route) => {
  217 |     await pending;
  218 |     await route
  219 |       .fulfill({ json: receipt({}, route.request().postDataJSON().text) })
  220 |       .catch(() => {});
  221 |   });
  222 |   await page.getByRole('button', { name: 'Edit C1', exact: true }).click();
  223 |   await page.locator('#live-edit-claim').fill('Another unverified claim.');
  224 |   const sent = page.waitForRequest('**/api/v1/analyze');
  225 |   await page.getByRole('button', { name: 'Save claim' }).click();
  226 |   await sent;
  227 |   await page
  228 |     .getByRole('button', { name: 'Cancel request', exact: true })
  229 |     .click();
  230 |   release();
  231 |   await expect(page.locator('#live-review-title')).toHaveText(original);
  232 | });
  233 | 
  234 | test('new investigation stays in live mode and clears the previous result', async ({
  235 |   page,
  236 | }) => {
  237 |   await prepare(page);
  238 |   await analyze(page);
  239 |   await page.getByRole('button', { name: 'Compare the cases' }).click();
  240 |   await page
  241 |     .getByRole('button', { name: 'New discussion', exact: true })
```