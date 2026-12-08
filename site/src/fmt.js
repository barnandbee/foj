// Formatting and escaping. Every value from the data files is text, never markup.

const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }
export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ESC[c])

export const isVal = (x) => x && typeof x === 'object' && 'v' in x && 'src' in x

const SUFFIX = { '%': '%', M: 'M', pp: 'pp', bn: 'bn' }

// A number as stored: integers get thousands separators, decimals keep their stored precision,
// negatives use a true minus sign. Nothing is rounded.
export function num(v) {
  if (typeof v !== 'number') return String(v)
  const s = Number.isInteger(v) ? Math.abs(v).toLocaleString('en-GB') : String(Math.abs(v))
  return (v < 0 ? '−' : '') + s
}

export function valText(rec, unit) {
  if (!isVal(rec)) return ''
  if (rec.t) return rec.t
  if (typeof rec.v === 'boolean') return rec.v ? 'Yes' : 'No'
  if (unit === 'USD') return '$' + num(rec.v)
  // Measured values carry one decimal; keep it when it is zero (JSON drops it).
  const n = rec.src !== 'printed' && Number.isInteger(rec.v) ? (rec.v < 0 ? '−' : '') + Math.abs(rec.v).toFixed(1) : num(rec.v)
  return n + (SUFFIX[unit] || '')
}

export const SRC = {
  printed: 'Printed in the report',
  measured: 'Measured from the chart geometry',
  colour: 'Read from the cell colour',
}

export function srcNote(rec) {
  if (!isVal(rec)) return ''
  if (rec.src === 'printed' && rec.where) {
    const p = rec.where.replace(/^text /, '')
    return `Stated in the report text (${p}); the chart itself does not print it.`
  }
  if (rec.src === 'printed') return 'Printed in the report.'
  if (rec.src === 'measured')
    return 'Measured from the chart geometry against its printed axis. Not printed in the report; can differ from the WEF figure by up to about 1 point.'
  if (rec.src === 'colour')
    return 'Read from the cell colour against the chart’s colour scale. Not printed in the report; treat as approximate.'
  return ''
}

// Tooltip payload: lines separated by \n; the first line is the value (shown strong).
export const tip = (...lines) => esc(lines.filter((l) => l !== '' && l != null).join('\n'))

// A value as an inline element, styled by provenance, with its tooltip.
export function val(rec, unit, context = '') {
  if (!isVal(rec)) return '<span class="v v-none">–</span>'
  const t = valText(rec, unit)
  return `<span class="v v-${rec.src}" tabindex="0" data-tip="${tip(t, context, srcNote(rec))}">${esc(t)}</span>`
}

export const pct = (x) => `${Math.max(0, Math.min(100, x)).toFixed(3)}%`

export function plural(n, one, many = one + 's') {
  return `${n.toLocaleString('en-GB')} ${n === 1 ? one : many}`
}

// Nice round ticks for an axis domain.
export function ticks(min, max, target = 5) {
  const span = max - min
  if (!(span > 0)) return [min]
  const raw = span / target
  const mag = 10 ** Math.floor(Math.log10(raw))
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= target + 0.5) || mag * 10
  const out = []
  for (let t = Math.ceil(min / step - 1e-9) * step; t <= max + 1e-9; t += step) out.push(+t.toFixed(10))
  return out
}

export function debounce(fn, ms) {
  let h
  return (...a) => {
    clearTimeout(h)
    h = setTimeout(() => fn(...a), ms)
  }
}
