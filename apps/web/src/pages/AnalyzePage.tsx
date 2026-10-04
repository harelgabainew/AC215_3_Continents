import { useState } from 'react';
import ClaimInput from '../components/ClaimInput';

const EXAMPLE_CLAIM = 'The unemployment rate increased from 2023 to 2024.';

export default function AnalyzePage() {
  const [text, setText] = useState('');

  return (
    <>
      <div className="page-heading">
        <p className="eyebrow">A new investigation</p>
        <h1>What’s the claim?</h1>
        <p>One claim. Checked against the data.</p>
      </div>
      <div className="input-grid">
        <section className="panel input-panel" aria-label="Claim input">
          <ClaimInput
            value={text}
            onChange={setText}
            onLoadExample={() => setText(EXAMPLE_CLAIM)}
            unavailableReason="Analysis isn't connected yet."
          />
        </section>
      </div>
    </>
  );
}
