import { useState } from 'react'
import { Area, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../api.js'
import { fmtINR, fmtLakh, fmtMonth } from '../format.js'
import { COLORS, ErrorNote, Evidence, Loading, axisProps } from './common.jsx'
import { useApi } from './useApi.js'

const TARGETS = { revenue: 'Revenue', expenses: 'Expenses', net_cash_flow: 'Net cash flow' }
const METHODS = {
  best: 'Best method (lowest backtest error)',
  naive: 'Naive (last month)',
  seasonal_naive: 'Seasonal naive (same month last year)',
  moving_average: 'Moving average (last 3 months)',
  prophet: 'Prophet (trend + yearly seasonality)',
  xgboost: 'XGBoost (lags + month of year)',
}
const shortName = (m) => METHODS[m]?.split(' (')[0] || m

export default function Forecast({ datasetId }) {
  const [target, setTarget] = useState('revenue')
  const [method, setMethod] = useState('best')
  const [horizon, setHorizon] = useState(6)
  const fc = useApi(() => api.forecast(datasetId, target, method, horizon), [datasetId, target, method, horizon])
  const cmp = useApi(() => api.compareBaselines(datasetId, target), [datasetId, target])

  const controls = (
    <div className="controls">
      <label>
        What to forecast
        <select value={target} onChange={(e) => setTarget(e.target.value)}>
          {Object.entries(TARGETS).map(([k, v]) => (
            <option key={k} value={k}>{v}</option>
          ))}
        </select>
      </label>
      <label>
        Method
        <select value={method} onChange={(e) => setMethod(e.target.value)}>
          {Object.entries(METHODS).map(([k, v]) => (
            <option key={k} value={k} disabled={Boolean(cmp.data?.unavailable?.[k])}>
              {v}{cmp.data?.unavailable?.[k] ? ' (not enough history)' : ''}
            </option>
          ))}
        </select>
      </label>
      <label>
        Months ahead: {horizon}
        <input type="range" min={1} max={12} value={horizon} onChange={(e) => setHorizon(Number(e.target.value))} />
      </label>
    </div>
  )

  if (fc.loading && !fc.data) return <>{controls}<Loading what="Running backtests (Prophet can take a few seconds on long histories)" /></>
  if (fc.error) return <>{controls}<ErrorNote error={fc.error} /></>

  const d = fc.data
  // Chart rows: history carries `actual`; forecast months carry `forecast` and the error band [lower, upper].
  const last = d.history[d.history.length - 1]
  const rows = [
    ...d.history.map((h) => ({ label: fmtMonth(h.month), actual: h.actual })),
    ...d.forecast.map((f) => ({ label: fmtMonth(f.month), forecast: f.forecast, band: [f.lower, f.upper] })),
  ]
  rows[d.history.length - 1].forecast = last.actual // join the two lines visually
  const mae = d.backtest.metrics.mae

  return (
    <>
      <p className="caption">
        Three simple baselines and two ML models (Prophet, XGBoost) are scored on the same backtest; "best" picks the
        lowest error. Prophet and XGBoost need at least 36 months of data. Every value below is computed by the backend.
      </p>
      {controls}
      <div className="card">
        <h3>
          {TARGETS[target]}: actual and forecast
          <span className="badge">{shortName(d.method)}</span>
        </h3>
        <ResponsiveContainer width="100%" height={320}>
          <ComposedChart data={rows} margin={{ top: 8, right: 12, left: 4, bottom: 0 }}>
            <CartesianGrid stroke={COLORS.grid} vertical={false} />
            <XAxis dataKey="label" {...axisProps} minTickGap={24} />
            <YAxis {...axisProps} tickFormatter={fmtLakh} width={70} domain={['auto', 'auto']} />
            <Tooltip formatter={(v) => (Array.isArray(v) ? `${fmtINR(v[0])} – ${fmtINR(v[1])}` : fmtINR(v))} />
            <Legend />
            <Area dataKey="band" name={`Error band (± backtest MAE ${fmtINR(mae)})`} fill={COLORS.s1} fillOpacity={0.12} stroke="none" />
            <Line type="monotone" dataKey="actual" name="Actual" stroke={COLORS.s1} strokeWidth={2} dot={{ r: 3 }} />
            <Line type="monotone" dataKey="forecast" name="Forecast" stroke={COLORS.s2} strokeWidth={2} strokeDasharray="6 4" dot={{ r: 4 }} />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      <div className="grid two" style={{ marginTop: 12 }}>
        <div className="card">
          <h3>Forecast values</h3>
          <div className="table-wrap">
            <table>
              <thead>
                <tr><th>Month</th><th className="num">Forecast</th><th className="num">Range (± MAE)</th></tr>
              </thead>
              <tbody>
                {d.forecast.map((f) => (
                  <tr key={f.month}>
                    <td>{fmtMonth(f.month)}</td>
                    <td className="num">{fmtINR(f.forecast)}</td>
                    <td className="num">{fmtINR(f.lower)} – {fmtINR(f.upper)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Evidence evidence={d.evidence[0]} title={`Evidence: ${fmtMonth(d.forecast[0].month)} forecast`} />
        </div>
        <div className="card">
          <h3>Backtest: how accurate is each method?</h3>
          <p className="caption">
            Each of the last {d.backtest.metrics.n} months was forecast using only the months before it, by every
            method. Lower error is better.
          </p>
          {cmp.data ? (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr><th>Method</th><th className="num">MAE</th><th className="num">RMSE</th><th className="num">MAPE</th></tr>
                </thead>
                <tbody>
                  {Object.entries(cmp.data.results)
                    .sort((a, b) => a[1].mae - b[1].mae)
                    .map(([name, r]) => (
                    <tr key={name}>
                      <td>
                        {shortName(name)}
                        {name === cmp.data.best && <span className="badge">lowest error</span>}
                      </td>
                      <td className="num">{fmtINR(r.mae)}</td>
                      <td className="num">{fmtINR(r.rmse)}</td>
                      <td className="num">{r.mape === null ? '—' : `${r.mape.toFixed(1)}%`}</td>
                    </tr>
                  ))}
                  {Object.keys(cmp.data.unavailable || {}).map((name) => (
                    <tr key={name} className="muted">
                      <td>{shortName(name)}</td>
                      <td colSpan={3}>not compared: needs at least 36 months of data</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : cmp.loading ? (
            <Loading what="Comparing methods" />
          ) : (
            <ErrorNote error={cmp.error} />
          )}
          <Evidence evidence={d.backtest.evidence} title="Evidence: backtest of the chosen method" />
        </div>
      </div>

      <div className="card" style={{ marginTop: 12 }}>
        <h3>Assumptions</h3>
        <ul>
          {d.assumptions.map((a) => (
            <li key={a}>{a}</li>
          ))}
        </ul>
      </div>
    </>
  )
}
