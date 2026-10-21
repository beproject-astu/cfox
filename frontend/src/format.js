// Display formatting only (no financial calculation happens in the browser).
const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 })

export const fmtINR = (v) => (v === null || v === undefined || Number.isNaN(v) ? '—' : inr.format(v))
export const fmtLakh = (v) => `₹${(v / 1e5).toLocaleString('en-IN', { maximumFractionDigits: 1 })} L`
export const fmtPct = (v, d = 1) => (v === null || v === undefined ? '—' : `${(v * 100).toFixed(d)}%`)
export const fmtMonths = (v) => (v === null || v === undefined ? 'Not burning cash' : `${v.toFixed(1)} months`)
export const fmtMonth = (ym) => {
  const [y, m] = ym.split('-').map(Number)
  return new Date(y, m - 1, 1).toLocaleDateString('en-IN', { month: 'short', year: 'numeric' })
}

// Evidence inputs mix money and non-money values; pick a format from the key name.
const PLAIN = /(months?|count|^n_|n_forecasts|employees|percent|pct|mape|training|debits|positives|negatives|^n$)/i
export const fmtInput = (key, value) => {
  if (value === null || value === undefined) return '—'
  if (Array.isArray(value)) return value.join(', ')
  if (typeof value === 'object') return Object.entries(value).map(([k, v]) => `${k}: ${fmtInput(key, v)}`).join(' · ')
  if (typeof value === 'number') return PLAIN.test(key) ? value.toLocaleString('en-IN', { maximumFractionDigits: 2 }) : fmtINR(value)
  return String(value)
}
