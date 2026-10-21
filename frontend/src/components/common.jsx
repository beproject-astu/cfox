import { fmtInput } from '../format.js'

export const COLORS = { s1: '#2a78d6', s2: '#eb6834', grid: '#e6e4df', ink2: '#52514e' }

export function Evidence({ evidence, title = 'Evidence' }) {
  if (!evidence) return null
  const shown = evidence.source_transaction_ids?.length ?? 0
  return (
    <details className="evidence">
      <summary>{title}</summary>
      <p>
        <strong>Formula:</strong> <code>{evidence.formula}</code>
      </p>
      {evidence.label && (
        <p>
          <strong>Result:</strong> {evidence.label}
        </p>
      )}
      {Object.keys(evidence.inputs || {}).length > 0 && (
        <div className="table-wrap">
          <table>
            <tbody>
              {Object.entries(evidence.inputs).map(([k, v]) => (
                <tr key={k}>
                  <td className="muted">{k}</td>
                  <td>{fmtInput(k, v)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {evidence.assumptions?.length > 0 && (
        <>
          <strong>Assumptions</strong>
          <ul>
            {evidence.assumptions.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </>
      )}
      {evidence.source_count > 0 && (
        <p className="muted">
          Source transactions: {evidence.source_count.toLocaleString('en-IN')}
          {shown < evidence.source_count ? ` (first ${shown}: ` : ' ('}
          {evidence.source_transaction_ids.slice(0, 8).join(', ')}
          {shown > 8 ? ', …)' : ')'}
        </p>
      )}
      {evidence.notes && <p className="muted">{evidence.notes}</p>}
    </details>
  )
}

export function Kpi({ label, value, evidence }) {
  return (
    <div className="card kpi">
      <div className="label">{label}</div>
      <div className="value">{value}</div>
      <Evidence evidence={evidence} />
    </div>
  )
}

export function Loading({ what = 'Loading' }) {
  return <p className="muted">{what}…</p>
}

export function ErrorNote({ error }) {
  return error ? <div className="notice bad">{error}</div> : null
}

// Recharts axis/tooltip helpers shared by every chart
export const axisProps = { tick: { fill: COLORS.ink2, fontSize: 12 }, stroke: COLORS.grid }
