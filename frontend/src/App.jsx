import { useState } from 'react'
import { api } from './api.js'
import Anomalies from './components/Anomalies.jsx'
import Forecast from './components/Forecast.jsx'
import Overview from './components/Overview.jsx'
import Scenarios from './components/Scenarios.jsx'
import { ErrorNote } from './components/common.jsx'

const TABS = [
  ['overview', 'Financial Overview'],
  ['forecast', 'Forecast'],
  ['scenarios', 'Scenario Simulator'],
  ['anomalies', 'Anomalies'],
]

export default function App() {
  const [dataset, setDataset] = useState(null)
  const [tab, setTab] = useState('overview')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const [file, setFile] = useState(null)
  const [opening, setOpening] = useState(4500000)
  const [months, setMonths] = useState(24)

  const load = async (fn) => {
    setBusy(true)
    setError(null)
    try {
      setDataset(await fn())
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <h1>CFOX</h1>
          <p>Financial Decision Intelligence for Indian MSMEs</p>
        </div>
        <div className="loader">
          <select aria-label="Sample history length" value={months} onChange={(e) => setMonths(Number(e.target.value))}>
            <option value={24}>24 months (Review 1)</option>
            <option value={60}>60 months (model comparison)</option>
          </select>
          <button className="btn primary" disabled={busy} onClick={() => load(() => api.loadSample(months))}>
            Use sample data
          </button>
          <span className="muted">or</span>
          <input type="file" accept=".csv" aria-label="Ledger CSV" onChange={(e) => setFile(e.target.files[0] || null)} />
          <label>
            Opening cash (₹)
            <input type="number" min={0} step={100000} value={opening} onChange={(e) => setOpening(Number(e.target.value))} />
          </label>
          <button className="btn" disabled={busy || !file} onClick={() => load(() => api.upload(file, opening))}>
            Upload ledger
          </button>
        </div>
      </header>

      <ErrorNote error={error} />

      {!dataset ? (
        <div className="empty">
          <p>Click <strong>Use sample data</strong>, or upload a ledger CSV, to begin.</p>
        </div>
      ) : (
        <>
          <div className="dataset">
            <span><strong>{dataset.name}</strong></span>
            <span>{dataset.source}</span>
            <span>Rows: <strong>{dataset.rows.toLocaleString('en-IN')}</strong></span>
            <span>Dates: <strong>{dataset.date_from} – {dataset.date_to}</strong></span>
            <span>{dataset.warnings.length ? `${dataset.warnings.length} validation warning(s)` : 'Validation: no issues found'}</span>
          </div>
          {dataset.warnings.length > 0 && (
            <div className="notice warn">
              <ul style={{ margin: 0 }}>{dataset.warnings.map((w) => <li key={w}>{w}</li>)}</ul>
            </div>
          )}
          <nav className="tabs">
            {TABS.map(([key, label]) => (
              <button key={key} className={`tab ${tab === key ? 'active' : ''}`} onClick={() => setTab(key)}>
                {label}
              </button>
            ))}
          </nav>
          {tab === 'overview' && <Overview datasetId={dataset.dataset_id} />}
          {tab === 'forecast' && <Forecast datasetId={dataset.dataset_id} />}
          {tab === 'scenarios' && <Scenarios datasetId={dataset.dataset_id} hasEmployees={dataset.has_employees} />}
          {tab === 'anomalies' && <Anomalies datasetId={dataset.dataset_id} />}
        </>
      )}

      <footer className="footer">
        Prototype on synthetic data. All figures are computed by the CFOX engine (Python); no AI language model is used for
        any number. Decisions remain with the user.
      </footer>
    </div>
  )
}
