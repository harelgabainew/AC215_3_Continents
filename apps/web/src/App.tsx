import './styles/global.css';

export default function App() {
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand" aria-label="Antagonist">
          antagonist<span>.</span>
        </div>
      </header>
      <main className="workspace">
        <div className="page-heading">
          <p className="eyebrow">A new investigation</p>
          <h1>What’s the claim?</h1>
          <p>One claim. Checked against the data.</p>
        </div>
      </main>
      <footer>
        <span>Antagonist</span>
        <span>Quantitative claims checked against versioned public data</span>
      </footer>
    </div>
  );
}
