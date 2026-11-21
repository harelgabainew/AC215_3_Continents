# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: discussion.spec.mjs >> production discussion routes persist source evidence, complete controlled roles and restore the owned job
- Location: tests/integration/discussion.spec.mjs:3:1

# Error details

```
Error: expect(locator).toBeVisible() failed

Locator: getByRole('heading', { name: 'Discussion completed', exact: true })
Expected: visible
Timeout: 25000ms
Error: element(s) not found

Call log:
  - Expect "toBeVisible" getByRole('heading', { name: 'Discussion completed', exact: true }) with timeout 25000ms
  - waiting for getByRole('heading', { name: 'Discussion completed', exact: true })

```

```yaml
- banner:
  - text: antagonist.
  - group: Live discussion
- main:
  - paragraph: A new investigation
  - heading "Follow the whole discussion." [level=1]
  - paragraph: One question. Every side of the evidence.
  - text: Live verification with source attribution and separate generated assessments.
  - group:
    - tablist:
      - tab "Discussion · Demo"
      - tab "Discussion · Live" [selected]
      - tab "Single claim"
      - tab "Screenshot · Demo"
    - tabpanel "Discussion · Live":
      - paragraph: Live discussion service enabled
      - button "Refresh status" [disabled]
      - paragraph: Enter a main post and up to 4 comments. Author labels are supplied by you; they are not verified identities. Every contribution stays in the review, including opinions and reactions.
      - group:
        - heading "Main post" [level=2]
        - text: Post author
        - textbox "Post author" [disabled]
        - text: Main post text
        - textbox "Main post text" [disabled]: UNRATE rose from January 2019 to June 2019.
        - heading "Comment 1" [level=2]
        - button "Remove comment 1" [disabled]
        - text: Comment 1 author
        - textbox "Comment 1 author" [disabled]: Participant B
        - text: Comment 1 text
        - textbox "Comment 1 text" [disabled]: I favor prioritizing employment.
        - text: Comment 1 replies to
        - combobox "Comment 1 replies to" [disabled]:
          - option "No explicit reply target" [disabled]
          - option "Main post — Post author" [disabled] [selected]
        - button "Add comment" [disabled]
        - group: Reference date and time zone
        - paragraph: Up to 8,000 characters and 240 extraction tokens per source; 600 tokens across the discussion. The server checks token limits; nothing is silently truncated. Leading and trailing whitespace is removed before submission.
        - text: 75 / 16,000 characters
        - button "Submitting discussion…" [disabled]
- contentinfo: Antagonist Live discussion · source attribution · independent factual checks
```

# Test source

```ts
  1  | import { test, expect } from '@playwright/test';
  2  | 
  3  | test('production discussion routes persist source evidence, complete controlled roles and restore the owned job', async ({
  4  |   page,
  5  | }) => {
  6  |   await page.goto('/');
  7  |   await page
  8  |     .getByRole('tab', { name: 'Discussion · Live', exact: true })
  9  |     .click();
  10 |   await expect(
  11 |     page.getByText('Live discussion service enabled', { exact: true }),
  12 |   ).toBeVisible();
  13 |   await page
  14 |     .getByLabel('Main post text', { exact: true })
  15 |     .fill('UNRATE rose from January 2019 to June 2019.');
  16 |   await page.getByRole('button', { name: 'Add comment', exact: true }).click();
  17 |   await page
  18 |     .getByLabel('Comment 1 author', { exact: true })
  19 |     .fill('Participant B');
  20 |   await page
  21 |     .getByLabel('Comment 1 text', { exact: true })
  22 |     .fill('I favor prioritizing employment.');
  23 |   await page
  24 |     .getByRole('button', { name: 'Analyze live discussion', exact: true })
  25 |     .click();
  26 |   await expect(
  27 |     page.getByRole('heading', { name: 'Discussion completed', exact: true }),
> 28 |   ).toBeVisible({ timeout: 25000 });
     |     ^ Error: expect(locator).toBeVisible() failed
  29 |   await expect(
  30 |     page.getByRole('heading', { name: 'Every contribution', exact: true }),
  31 |   ).toBeVisible();
  32 |   await expect(
  33 |     page.getByText('I favor prioritizing employment.', { exact: true }).first(),
  34 |   ).toBeVisible();
  35 |   await expect(
  36 |     page.getByRole('region', { name: 'Arbiter assessment' }),
  37 |   ).toContainText('completed');
  38 |   await page
  39 |     .getByRole('button', { name: 'Inspect post / C1 evidence', exact: true })
  40 |     .click();
  41 |   await expect(page.getByRole('dialog')).toContainText('Unemployment Rate');
  42 |   await page.keyboard.press('Escape');
  43 |   await page.reload();
  44 |   await expect(
  45 |     page.getByRole('heading', { name: 'Discussion completed', exact: true }),
  46 |   ).toBeVisible();
  47 |   await page.screenshot({
  48 |     path: test.info().outputPath('discussion-real-http.png'),
  49 |     fullPage: true,
  50 |   });
  51 |   await page
  52 |     .getByRole('button', { name: 'Edit discussion and start a new job' })
  53 |     .click();
  54 |   await expect(page.getByLabel('Main post text', { exact: true })).toHaveValue(
  55 |     'UNRATE rose from January 2019 to June 2019.',
  56 |   );
  57 |   await expect(
  58 |     page.getByRole('heading', { name: 'Every contribution', exact: true }),
  59 |   ).toHaveCount(0);
  60 | });
  61 | 
```