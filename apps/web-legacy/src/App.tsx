import { useCallback, useEffect, useState } from 'react';
import './styles/global.css';
import { analyzeClaim, fetchReadiness, isAbortError, type ApiFailure, type Readiness } from './api/client';
import FixtureBanner from './components/FixtureBanner';
import TopBar from './components/TopBar';
import AnalyzePage from './pages/AnalyzePage';

type FixtureModule = typeof import('./fixtures/scenarios');

/** Explicit opt-in only. Anything other than "true" means real API only, with no fixture fallback. */
const FIXTURES_ENABLED = import.meta.env.VITE_ENABLE_FIXTURES === 'true';

const EXAMPLE_CLAIM = 'The U.S. unemployment rate increased from May 2024 to June 2024.';

export default function App() {
  const [fixtures, setFixtures] = useState<FixtureModule | null>(null);
  const [scenarioId, setScenarioId] = useState('supported');
  const [readiness, setReadiness] = useState<Readiness | null>(null);

  useEffect(() => {
    if (FIXTURES_ENABLED) import('./fixtures/scenarios').then(setFixtures);
  }, []);

  const recheck = useCallback((signal?: AbortSignal) => {
    if (FIXTURES_ENABLED) return;
    setReadiness(null);
    fetchReadiness(signal).then(setReadiness, (error) => {
      if (!isAbortError(error)) throw error;
    });
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    recheck(controller.signal);
    return () => controller.abort();
  }, [recheck]);

  function handleFailure(failure: ApiFailure) {
    if (failure.kind === 'not_ready' || failure.kind === 'network') recheck();
  }

  const scenario = fixtures?.FIXTURE_SCENARIOS.find((s) => s.id === scenarioId);

  return (
    <div className="app-shell">
      {FIXTURES_ENABLED && fixtures && (
        <FixtureBanner
          scenarios={fixtures.FIXTURE_SCENARIOS}
          scenarioId={scenarioId}
          onScenarioChange={setScenarioId}
        />
      )}
      <TopBar fixtureMode={FIXTURES_ENABLED} readiness={readiness} onRecheck={() => recheck()} />
      <main className="workspace">
        {FIXTURES_ENABLED ? (
          fixtures && (
            <AnalyzePage
              analyze={(_text, signal) => fixtures.runFixture(scenarioId, signal)}
              exampleText={scenario?.claimText ?? ''}
              followExample
            />
          )
        ) : (
          <AnalyzePage analyze={analyzeClaim} exampleText={EXAMPLE_CLAIM} onFailure={handleFailure} />
        )}
      </main>
      <footer>
        <span>Antagonist</span>
        <span>
          {FIXTURES_ENABLED
            ? 'Fixture mode · synthetic responses · not FRED evidence'
            : '1,000 FRED series · exact observation comparisons'}
        </span>
      </footer>
    </div>
  );
}
