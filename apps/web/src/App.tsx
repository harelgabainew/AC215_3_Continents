import './styles/global.css';
import AnalyzePage from './pages/AnalyzePage';

export default function App() {
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand" aria-label="Antagonist">
          antagonist<span>.</span>
        </div>
      </header>
      <main className="workspace">
        <AnalyzePage />
      </main>
      <footer>
        <span>Antagonist</span>
        <span>Quantitative claims checked against versioned public data</span>
      </footer>
    </div>
  );
}
