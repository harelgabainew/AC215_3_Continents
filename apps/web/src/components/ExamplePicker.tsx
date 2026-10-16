import { useEffect, useState } from 'react';

export interface SeriesExamples {
  series_id: string;
  title: string;
  units: string;
  frequency: string;
  seasonal_adjustment: string;
  examples: Record<'higher' | 'lower' | 'unchanged', string>;
}

export function filterSeries(rows: SeriesExamples[], query: string): SeriesExamples[] {
  const words = query.toLowerCase().trim().split(/\s+/);
  return rows.filter((row) => words.every((word) => `${row.series_id} ${row.title}`.toLowerCase().includes(word)));
}

const STARTERS = [
  ['Unemployment', 'The U.S. unemployment rate increased from May 2024 to June 2024.'],
  ['Payroll employment', 'The U.S. total nonfarm payroll employment increased from May 2024 to June 2024.'],
  ['Consumer price index', 'The U.S. consumer price index increased from May 2024 to June 2024.'],
  ['Amount of change', 'The U.S. unemployment rate increased by 0.2 percentage points from May 2024 to June 2024.'],
  ['Percent change', 'UNRATE increased by 5.13% from May 2024 to June 2024.'],
  ['Year over year', 'CPIAUCSL increased year over year in June 2024.'],
  ['Annual average', 'UNRATE annual average increased from 2023 to 2024.'],
  ['More wording', 'The U.S. headline unemployment rate increased from May 2024 to June 2024.'],
];

export default function ExamplePicker({ onSelect, disabled }: { onSelect: (text: string) => void; disabled: boolean }) {
  const [rows, setRows] = useState<SeriesExamples[]>([]);
  const [query, setQuery] = useState('');
  const [selected, setSelected] = useState('UNRATE');
  const [operator, setOperator] = useState<'higher' | 'lower' | 'unchanged'>('higher');
  const [error, setError] = useState('');
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/v1/examples', { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error('Example catalog could not be loaded.');
        const body = await response.json();
        setRows(body.series);
      })
      .catch((error: Error) => { if (error.name !== 'AbortError') setError('Example catalog could not be loaded. Reload to retry.'); });
    return () => controller.abort();
  }, []);
  const filtered = filterSeries(rows, query);
  const series = filtered.find((row) => row.series_id === selected) ?? filtered[0];

  return (
    <details className="example-picker">
      <summary>Explore examples{rows.length ? ` ? ${rows.length.toLocaleString()} FRED series` : ''}</summary>
      <div className="example-starters">
        {STARTERS.map(([label, text]) => <button key={label} type="button" className="text-button" disabled={disabled} onClick={() => onSelect(text)}>{label}</button>)}
      </div>
      <label>Find a series
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search by name or series ID" disabled={disabled} />
      </label>
      <label>Series ({filtered.length.toLocaleString()} matches)
        <select value={series?.series_id ?? ''} onChange={(event) => setSelected(event.target.value)} disabled={disabled || !filtered.length}>
          {!filtered.length && <option value="">No matching series</option>}
          {filtered.map((row) => <option key={row.series_id} value={row.series_id}>{row.series_id} ? {row.title}</option>)}
        </select>
      </label>
      <label>Comparison
        <select value={operator} onChange={(event) => setOperator(event.target.value as typeof operator)} disabled={disabled}>
          <option value="higher">Increased</option><option value="lower">Decreased</option><option value="unchanged">Unchanged</option>
        </select>
      </label>
      {series && <p>{series.frequency} ? {series.units} ? {series.seasonal_adjustment}</p>}
      <button type="button" className="text-button" disabled={disabled || !series} onClick={() => series && onSelect(series.examples[operator])}>Use selected example</button>
      <p>Examples are claims to check. FRED values are fetched when you analyze; no verdict is assumed. Catalog examples compare the first and last observation dates listed in the metadata.</p>
      {error && <p role="alert">{error}</p>}
    </details>
  );
}
