import { useMemo, useState } from 'react'
import { api } from '../api.js'
import { fmtINR, fmtPct } from '../format.js'
import { ErrorNote, Evidence, Kpi, Loading } from './common.jsx'
import { useApi } from './useApi.js'

export default function Anomalies({ datasetId }) {
  const { data, error, loading } = useApi(() => api.anomalies(datasetId), [datasetId])
  const [tag, setTag] = useState('')
  const tags = useMemo(() => (data ? [...new Set(data.flags.flatMap((f) => f.reason_tags))].sort() : []), [data])
  if (loading) return <Loading what="Scoring payments" />
  if (error) return <ErrorNote error={error} />

  const flags = tag ? data.flags.filter((f) => f.reason_tags.includes(tag)) : data.flags
  const ev = data.evaluation
  const mo = data.evaluation_model_only
  return (
    <>
      <p className="caption">
        Payments flagged by the Isolation Forest model and by a duplicate-payment rule (same vendor and amount within 3
        days). A flag means <strong>unusual / needs review</strong>, not wrongdoing.
      </p>
      <div className="grid kpis">
        <Kpi label="Payments flagged for review" value={`${data.flags.length} of ${data.debits_scored.toLocaleString('en-IN')}`} evidence={data.evidence} />
      </div>
      <div className="card" style={{ marginTop: 12 }}>
        <div className="controls">
          <label>
            Filter by reason
            <select value={tag} onChange={(e) => setTag(e.target.value)}>
              <option value="">All reasons</option>
              {tags.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </label>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr><th>Transaction</th><th>Date</th><th>Vendor</th><th>Category</th><th>Method</th><th className="num">Amount</th><th className="num">Score</th><th>Detected by</th><th>Why it needs review</th></tr>
            </thead>
            <tbody>
              {flags.map((f) => (
                <tr key={f.transaction_id}>
                  <td style={{ whiteSpace: 'nowrap' }}>{f.transaction_id}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>{f.date}</td>
                  <td>{f.vendor}</td>
                  <td>{f.category}</td>
                  <td>{f.payment_method}</td>
                  <td className="num">{fmtINR(f.amount)}</td>
                  <td className="num">{f.anomaly_score.toFixed(3)}</td>
                  <td style={{ whiteSpace: 'nowrap' }}>{f.detected_by}</td>
                  <td>{f.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      {ev && (
        <div className="card" style={{ marginTop: 12 }}>
          <h3>Evaluation on injected anomalies</h3>
          <p className="caption">The sample generator injected known anomalies and stored their IDs separately; the model never sees these labels.</p>
          <div className="grid kpis">
            <Kpi label="Precision" value={fmtPct(ev.precision)} />
            <Kpi label="Recall" value={fmtPct(ev.recall)} />
            <Kpi label="Caught" value={`${ev.true_positives} of ${ev.true_positives + ev.false_negatives}`} />
            <Kpi label="Flags not in ground truth" value={ev.false_positives} />
          </div>
          {mo && (
            <div className="table-wrap" style={{ marginTop: 10 }}>
              <table>
                <thead><tr><th>Detector</th><th className="num">Flags</th><th className="num">Precision</th><th className="num">Recall</th><th className="num">Duplicates caught</th></tr></thead>
                <tbody>
                  <tr><td>Isolation Forest only (Review 1)</td><td className="num">{mo.true_positives + mo.false_positives}</td><td className="num">{fmtPct(mo.precision)}</td><td className="num">{fmtPct(mo.recall)}</td><td className="num">{mo.by_type.duplicate_payment?.caught ?? 0} of {mo.by_type.duplicate_payment?.injected ?? 0}</td></tr>
                  <tr><td><strong>Isolation Forest + duplicate rule</strong></td><td className="num">{ev.true_positives + ev.false_positives}</td><td className="num">{fmtPct(ev.precision)}</td><td className="num">{fmtPct(ev.recall)}</td><td className="num">{ev.by_type.duplicate_payment?.caught ?? 0} of {ev.by_type.duplicate_payment?.injected ?? 0}</td></tr>
                </tbody>
              </table>
            </div>
          )}
          <div className="table-wrap" style={{ marginTop: 10 }}>
            <table>
              <thead><tr><th>Injected type</th><th className="num">Injected</th><th className="num">Caught</th><th className="num">Recall</th></tr></thead>
              <tbody>
                {Object.entries(ev.by_type).map(([k, v]) => (
                  <tr key={k}><td>{k.replaceAll('_', ' ')}</td><td className="num">{v.injected}</td><td className="num">{v.caught}</td><td className="num">{fmtPct(v.recall)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <Evidence evidence={ev.evidence} />
        </div>
      )}
    </>
  )
}
