import { useEffect, useState } from 'react';
import './styles/global.css';
import FixtureBanner from './components/FixtureBanner';
import AnalyzePage from './pages/AnalyzePage';

type FixtureModule = typeof import('./fixtures/scenarios');

/** Explicit opt-in only. Anything other than "true" means fixtures are off. */
const FIXTURES_ENABLED = import.meta.env.VITE_ENABLE_FIXTURES === 'true';

const EXAMPLE_CLAIM = 'The unemployment rate increased from 2023 to 2024.';

export default function App() {
  const [fixtures, setFixtures] = useState<FixtureModule | null>(null);
  const [scenarioId, setScenarioId] = useState('supported');

  useEffect(() => {
    if (FIXTURES_ENABLED) import('./fixtures/scenarios').then(setFixtures);
  }, []);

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
      <header className="topbar">
        <div className="brand" aria-label="Antagonist">
          antagonist<span>.</span>
        </div>
      </header>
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
          <AnalyzePage
            exampleText={EXAMPLE_CLAIM}
            unavailableReason="The real API connection is added in the next step."
          />
        )}
      </main>
      <footer>
        <span>Antagonist</span>
        <span>
          {FIXTURES_ENABLED
            ? 'Fixture mode · synthetic responses · not FRED evidence'
            : 'Quantitative claims checked against versioned public data'}
        </span>
      </footer>
    </div>
  );
}
