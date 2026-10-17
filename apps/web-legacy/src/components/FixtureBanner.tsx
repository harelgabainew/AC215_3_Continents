interface FixtureBannerProps {
  scenarios: { id: string; label: string }[];
  scenarioId: string;
  onScenarioChange: (id: string) => void;
}

/** Unmissable fixture-mode banner (REQ-UI-003). Fixture output is synthetic and never real evidence. */
export default function FixtureBanner({ scenarios, scenarioId, onScenarioChange }: FixtureBannerProps) {
  return (
    <div className="fixture-banner" role="status">
      <span>
        <strong>FIXTURE MODE</strong>
        Responses are synthetic test data from packages/contracts/examples, not FRED evidence or model output.
      </span>
      <label>
        Scenario
        <select value={scenarioId} onChange={(event) => onScenarioChange(event.target.value)}>
          {scenarios.map((s) => (
            <option key={s.id} value={s.id}>
              {s.label}
            </option>
          ))}
        </select>
      </label>
    </div>
  );
}
