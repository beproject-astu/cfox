import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api.js'
import { fmtINR, fmtLakh, fmtMonth, fmtMonths, fmtPct } from '../format.js'
import { COLORS, ErrorNote, Kpi, Loading, axisProps } from './common.jsx'
import { useApi } from './useApi.js'

export default function Overview({ datasetId }) {
  const summary = useApi(() => api.summary(datasetId), [datasetId])
  const monthly = useApi(() => api.monthly(datasetId), [datasetId])
  if (summary.loading || monthly.loading) return <Loading />
  if (summary.error || monthly.error) return <ErrorNote error={summary.error || monthly.error} />

  const m = summary.data.metrics
  const rows = monthly.data.map((r) => ({ ...r, label: fmtMonth(r.month) }))
  const kpis = [
    ['Cash balance', fmtINR(m.cash_balance.value), m.cash_balance],
    ['Gross burn (per month)', fmtINR(m.gross_burn.value), m.gross_burn],
    ['Net burn (per month)', fmtINR(m.net_burn.value), m.net_burn],
    ['Runway', m.runway_months.label || fmtMonths(m.runway_months.value), m.runway_months],
    ['Gross margin', fmtPct(m.gross_margin.value), m.gross_margin],
    ['Net profit margin', fmtPct(m.net_margin.value), m.net_margin],
  ]
  return (
    <>
      <p className="caption">
        Data through {m.cash_balance.inputs.as_of}. Burn and runway use the last 3 complete months; margins use{' '}
        {m.gross_margin.inputs.period}.
      </p>
      <div className="grid kpis six">
        {kpis.map(([label, value, ev]) => (
          <Kpi key={label} label={label} value={value} evidence={ev} />
        ))}
      </div>
      <div className="grid two" style={{ marginTop: 12 }}>
        <div className="card">
          <h3>Monthly revenue vs expenses</h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={rows} margin={{ top: 8, right: 12, left: 4, bottom: 0 }}>
              <CartesianGrid stroke={COLORS.grid} vertical={false} />
              <XAxis dataKey="label" {...axisProps} minTickGap={24} />
              <YAxis {...axisProps} tickFormatter={fmtLakh} width={70} />
              <Tooltip formatter={(v) => fmtINR(v)} />
              <Legend />
              <Line type="monotone" dataKey="revenue" name="Revenue" stroke={COLORS.s1} strokeWidth={2} dot={{ r: 3 }} />
              <Line type="monotone" dataKey="expenses" name="Expenses" stroke={COLORS.s2} strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h3>Cash balance (month end)</h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={rows} margin={{ top: 8, right: 12, left: 4, bottom: 0 }}>
              <CartesianGrid stroke={COLORS.grid} vertical={false} />
              <XAxis dataKey="label" {...axisProps} minTickGap={24} />
              <YAxis {...axisProps} tickFormatter={fmtLakh} width={70} domain={['auto', 'auto']} />
              <Tooltip formatter={(v) => fmtINR(v)} />
              <Line type="monotone" dataKey="cash_balance" name="Cash balance" stroke={COLORS.s1} strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </>
  )
}
