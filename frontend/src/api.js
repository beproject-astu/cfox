// Thin client for the CFOX FastAPI backend. All numbers come from the API.
async function request(path, options = {}) {
  const res = await fetch(`/api${path}`, options)
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail ?? body)
    throw new Error(detail || `Request failed (${res.status})`)
  }
  return body
}

const post = (path, json) =>
  request(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(json) })

export const api = {
  loadSample: (months = 24) => request(`/datasets/sample?months=${months}`, { method: 'POST' }),
  upload: (file, openingCash) => {
    const form = new FormData()
    form.append('file', file)
    form.append('opening_cash_balance', String(openingCash))
    return request('/datasets/upload', { method: 'POST', body: form })
  },
  summary: (id) => request(`/datasets/${id}/summary`),
  monthly: (id) => request(`/datasets/${id}/monthly`),
  salaryReference: (id) => request(`/datasets/${id}/salary-reference`),
  revenueChange: (id, pct) => post(`/datasets/${id}/scenarios/revenue-change`, { pct }),
  hiring: (id, n, salary) => post(`/datasets/${id}/scenarios/hiring`, { n_employees: n, monthly_salary_each: salary }),
  anomalies: (id) => request(`/datasets/${id}/anomalies`),
  forecast: (id, target, method, horizon) =>
    request(`/datasets/${id}/forecast?target=${target}&method=${method}&horizon=${horizon}`),
  compareBaselines: (id, target) => request(`/datasets/${id}/forecast/compare?target=${target}`),
}
