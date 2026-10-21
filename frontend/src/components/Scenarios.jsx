import { useEffect, useState } from 'react'
import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api.js'
import { fmtINR, fmtLakh } from '../format.js'
import { COLORS, ErrorNote, Evidence, Loading, axisProps } from './common.jsx'

const fmtMetric = (key, v) => (v === null ? 'Not burning cash' : key === 'runway_months' ? v.toFixed(1) : fmtINR(v))
const fmtChange = (key, v) => (v === null ? '—' : key === 'runway_months' ? (v > 0 ? '+' : '') + v.toFixed(1) : (v > 0 ? '+' : '') + fmtINR(v))

export default function Scenarios({ datasetId, hasEmployees }) {
  const [kind, setKind] = useState('revenue')
  const [pct, setPct] = useState(-15)
  const [n, setN] = useState(3)
  const [salary, setSalary] = useState(25000)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [ref, setRef] = useState(null)

  useEffect(() => {
    if (hasEmployees) api.salaryReference(datasetId).then(setRef).catch(() => setRef(null))
  }, [datasetId, hasEmployees])

  useEffect(() => {
    let alive = true
    const call = kind === 'revenue' ? api.revenueChange(datasetId, pct) : api.hiring(datasetId, n, salary)
    call.then((r) => alive && (setResult(r), setError(null))).catch((e) => alive && setError(e.message))
    return () => { alive = false }
  }, [datasetId, kind, pct, n, salary])

  return (
    <>
      <p className="caption">What-if calculations on the last-3-month baseline. The simulator shows outcomes; it does not recommend or execute any decision.</p>
      <div className="controls">
        <label>
          Scenario
          <select value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="revenue">Revenue change</option>
            <option value="hiring">Hiring</option>
          </select>
        </label>
        {kind === 'revenue' ? (
          <label>
            Change in monthly revenue: {pct > 0 ? '+' : ''}{pct}%
            <input type="range" min={-50} max={50} value={pct} onChange={(e) => setPct(Number(e.target.value))} />
          </label>
        ) : (
          <>
            <label>
              New employees
              <input type="number" min={0} max={50} value={n} onChange={(e) => setN(Math.max(0, Number(e.target.value)))} />
            </label>
            <label>
              Monthly salary each (₹)
              <input type="number" min={0} step={1000} value={salary} onChange={(e) => setSalary(Math.max(0, Number(e.target.value)))} />
            </label>
          </>
        )}
      </div>
      {kind === 'hiring' && ref && (
        <p className="caption">
          Reference from the employee table: median salary {fmtINR(ref.overall_median)}; by department:{' '}
          {Object.entries(ref.by_department).map(([k, v]) => `${k} ${fmtINR(v)}`).join(', ')}
        </p>
      )}
      <ErrorNote error={error} />
      {!result ? <Loading what="Simulating" /> : <ScenarioResult r={result} />}
    </>
  )
}

function ScenarioResult({ r }) {
  const { before: zb, after: za } = r.cash_zero_month
  return (
    <>
      <div className="grid two">
        <div className="card">
          <h3>Before vs after</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Metric</th><th className="num">Before</th><th className="num">After</th><th className="num">Change</th></tr>
              </thead>
              <tbody>
                {r.comparison.map((c) => (
                  <tr key={c.key}>
                    <td>{c.metric}</td>
                    <td className="num">{fmtMetric(c.key, c.before)}</td>
                    <td className="num">{fmtMetric(c.key, c.after)}</td>
                    <td className="num">{fmtChange(c.key, c.change)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {za ? (
            <div className="notice warn">With this scenario, projected cash reaches zero in <strong>{za}</strong>{zb ? ` (baseline: ${zb}).` : ' (baseline: stays above zero for 12 months).'}</div>
          ) : zb ? (
            <div className="notice good">Baseline cash reaches zero in {zb}; with this scenario it stays above zero for 12 months.</div>
          ) : (
            <div className="notice good">Projected cash stays above zero for the next 12 months in both cases.</div>
          )}
        </div>
        <div className="card">
          <h3>Projected cash, next 12 months</h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={r.projection} margin={{ top: 8, right: 12, left: 4, bottom: 0 }}>
              <CartesianGrid stroke={COLORS.grid} vertical={false} />
              <XAxis dataKey="month" {...axisProps} minTickGap={20} />
              <YAxis {...axisProps} tickFormatter={fmtLakh} width={70} />
              <Tooltip formatter={(v) => fmtINR(v)} />
              <Legend />
              <ReferenceLine y={0} stroke={COLORS.ink2} />
              <Line dataKey="cash_before" name="Before (baseline)" stroke={COLORS.s1} strokeWidth={2} dot={{ r: 3 }} />
              <Line dataKey="cash_after" name="After (scenario)" stroke={COLORS.s2} strokeWidth={2} strokeDasharray="6 4" dot={{ r: 4 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
      <div className="grid two" style={{ marginTop: 12 }}>
        <div className="card">
          <h3>Assumptions</h3>
          <ul>{r.assumptions.map((a) => <li key={a}>{a}</li>)}</ul>
        </div>
        <div className="card">
          <h3>Evidence</h3>
          {r.evidence.map((ev) => (
            <Evidence key={ev.metric} evidence={ev} title={`${ev.metric.replace('after.', '').replaceAll('_', ' ')} (after)`} />
          ))}
        </div>
      </div>
    </>
  )
}
