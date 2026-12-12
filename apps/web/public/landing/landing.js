import { sampleResults } from './sample-results.js';

const numberFormat = new Intl.NumberFormat('en-US', {
  minimumFractionDigits: 1,
  maximumFractionDigits: 4,
});
const monthFormat = new Intl.DateTimeFormat('en-US', {
  month: 'long',
  year: 'numeric',
  timeZone: 'UTC',
});
const savedDateFormat = new Intl.DateTimeFormat('en-US', {
  dateStyle: 'medium',
  timeZone: 'UTC',
});

function setText(root, selector, text) {
  root.querySelector(selector).textContent = text;
}

function setDate(time, date, format) {
  time.dateTime = date;
  time.textContent = format.format(new Date(date));
}

function setPressed(buttons, selected) {
  for (const button of buttons) {
    button.setAttribute('aria-pressed', String(button === selected));
  }
}

function showQuote(quote, source, excerpt) {
  const start = excerpt ? source.indexOf(excerpt) : -1;
  if (start < 0) {
    quote.textContent = source;
    return;
  }

  const mark = document.createElement('mark');
  mark.textContent = excerpt;
  quote.replaceChildren(
    source.slice(0, start),
    mark,
    source.slice(start + excerpt.length),
  );
}

function buildEvidence(section, evidence) {
  const panel = section
    .querySelector('#sample-evidence-template')
    .content.cloneNode(true);
  const source = panel.querySelector('[data-series-link]');
  source.href = 'https://fred.stlouisfed.org/series/' + evidence.series;
  source.textContent = evidence.name;
  source.setAttribute('aria-label', evidence.name + ' on FRED');
  setText(
    panel,
    '[data-series-meta]',
    evidence.series + ' · ' + evidence.units,
  );
  setText(panel, '[data-change-value]', evidence.change);
  setText(panel, '[data-change-unit]', evidence.changeUnit);

  const observationTemplate = section.querySelector(
    '#sample-observation-template',
  );
  const observations = panel.querySelector('.sample-observations');
  const maximum = Math.max(...evidence.observations.map(({ value }) => value));
  for (const { date, value } of evidence.observations) {
    const row = observationTemplate.content.cloneNode(true);
    setDate(row.querySelector('time'), date, monthFormat);
    setText(row, 'strong', numberFormat.format(value));
    row.querySelector('.sample-bar > span').style.width =
      (100 * value) / maximum + '%';
    observations.append(row);
  }

  const [earlier, later] = evidence.observations.map(({ value }) =>
    numberFormat.format(value),
  );
  const difference = later + ' − ' + earlier;
  const formula = evidence.relative
    ? '(' + difference + ') ÷ ' + earlier + ' × 100'
    : difference;
  setText(panel, '[data-formula]', formula);
  return panel;
}

function initializeExamples(section) {
  const modeButtons = section.querySelectorAll('[data-sample-mode]');
  const entryList = section.querySelector('[data-sample-entries]');
  const receipt = section.querySelector('#sample-receipt');
  const quote = section.querySelector('[data-sample-quote]');
  const status = section.querySelector('[data-sample-status]');
  const finding = section.querySelector('[data-sample-finding]');
  const context = section.querySelector('#sample-context');
  const reports = section.querySelector('#sample-report');
  const announcement = section.querySelector('[data-sample-announcement]');
  let sample;

  function addCitations(container, references, showMeasurements = false) {
    const citations = document.createElement('ul');
    citations.className = 'sample-citations';
    citations.setAttribute('aria-label', 'Cited evidence');
    for (const id of references) {
      const item = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      if (id === 'statistical-context') {
        button.textContent = 'Statistical context';
        button.setAttribute('aria-label', 'Inspect statistical context');
        button.setAttribute('aria-controls', 'sample-context');
        button.addEventListener('click', () => {
          context.open = true;
          context.querySelector('summary').focus();
        });
      } else {
        const entry = sample.entries.find((candidate) => candidate.id === id);
        button.textContent = entry.label;
        button.setAttribute('aria-label', 'Inspect ' + entry.label);
        if (showMeasurements && entry.evidence) {
          const { change, changeUnit } = entry.evidence;
          const label = document.createElement('span');
          const value = document.createElement('strong');
          const unit = document.createElement('small');
          label.textContent = entry.label;
          value.textContent = change;
          unit.textContent = changeUnit;
          button.replaceChildren(label, value, unit);
          button.setAttribute('aria-description', change + ' ' + changeUnit);
        }
        button.setAttribute('aria-controls', 'sample-receipt');
        button.addEventListener('click', () => {
          showEntry(entry);
          receipt.focus();
        });
      }
      item.append(button);
      citations.append(item);
    }
    container.append(citations);
  }

  function showEntry(entry) {
    const pickerEntryId = entry.pickerEntryId ?? entry.id;
    const selected = entryList.querySelector(
      'button[value="' + pickerEntryId + '"]',
    );
    setPressed(entryList.querySelectorAll('button'), selected);

    const source = sample.sources[entry.source];
    setText(receipt, '[data-sample-source]', source.label);
    showQuote(quote, source.text, entry.excerpt);
    setText(receipt, '#sample-receipt-title', entry.title);
    status.textContent = entry.status;
    status.dataset.status = entry.status;

    if (entry.evidence) {
      finding.replaceChildren(buildEvidence(section, entry.evidence));
    } else {
      const note = document.createElement('p');
      note.className = 'sample-note';
      note.textContent = entry.note;
      finding.replaceChildren(note);
      if (entry.citations) addCitations(finding, entry.citations);
    }

    announcement.textContent = entry.title + '. ' + entry.status + '.';
  }

  function showSample(button) {
    sample = sampleResults[button.dataset.sampleMode];
    setPressed(modeButtons, button);
    setText(section, '[data-sample-title]', sample.title);
    setText(section, '[data-sample-summary]', sample.summary);
    setDate(
      section.querySelector('[data-sample-date]'),
      sample.savedOn,
      savedDateFormat,
    );
    setText(section, '#sample-picker-title', sample.listLabel);
    setText(section, '#sample-report-title', sample.reportLabel);

    const entryTemplate = section.querySelector('#sample-entry-template');
    entryList.replaceChildren();
    for (const entry of sample.entries) {
      if (entry.pickerEntryId) continue;
      const row = entryTemplate.content.cloneNode(true);
      const choice = row.querySelector('button');
      const state = row.querySelector('[data-entry-status]');
      choice.value = entry.id;
      setText(row, '[data-entry-label]', entry.pickerLabel ?? entry.label);
      state.textContent = entry.status;
      state.dataset.status = entry.status;
      choice.addEventListener('click', () => showEntry(entry));
      entryList.append(row);
    }

    const reportTemplate = section.querySelector('#sample-report-template');
    reports.replaceChildren();
    for (const report of sample.reports) {
      const card = reportTemplate.content.cloneNode(true);
      const article = card.querySelector('article');
      if (report.role) article.dataset.role = report.role;
      setText(card, 'h5', report.title);
      setText(card, 'p', report.text);
      if (report.quote) {
        const quote = card.querySelector('blockquote');
        quote.textContent = report.quote;
        quote.hidden = false;
      }
      if (report.citations)
        addCitations(article, report.citations, report.role === 'support');
      reports.append(card);
    }

    context.open = false;
    context.hidden = !sample.statisticalContext;
    if (sample.statisticalContext) {
      for (const [field, value] of Object.entries(sample.statisticalContext)) {
        setText(context, '[data-context-' + field + ']', value);
      }
    }
    showEntry(sample.entries[0]);
  }

  showSample(modeButtons[0]);
  section.querySelector('#sample-example').hidden = false;
  for (const button of modeButtons) {
    button.addEventListener('click', () => {
      if (button.getAttribute('aria-pressed') === 'false') showSample(button);
    });
    button.disabled = false;
  }
}

const { search, hash } = window.location;
if (new URLSearchParams(search).has('preparation')) {
  window.location.replace('/app' + search + hash);
} else {
  initializeExamples(document.getElementById('live-proof'));
}
