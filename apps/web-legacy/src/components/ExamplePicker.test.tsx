import { describe, expect, it } from 'vitest';
import { filterSeries, type SeriesExamples } from './ExamplePicker';

const rows = [
  { series_id: 'UNRATE', title: 'Unemployment Rate' },
  { series_id: 'PAYEMS', title: 'All Employees, Total Nonfarm' },
  { series_id: 'CPIAUCSL', title: 'Consumer Price Index for All Urban Consumers' },
] as SeriesExamples[];

describe('series example search', () => {
  it('finds IDs and multiword names without confusing employment and unemployment', () => {
    expect(filterSeries(rows, 'payems').map((row) => row.series_id)).toEqual(['PAYEMS']);
    expect(filterSeries(rows, 'consumer index').map((row) => row.series_id)).toEqual(['CPIAUCSL']);
    expect(filterSeries(rows, 'unemployment').map((row) => row.series_id)).toEqual(['UNRATE']);
    expect(filterSeries(rows, '')).toEqual(rows);
    expect(filterSeries(rows, 'missing')).toEqual([]);
  });
});
