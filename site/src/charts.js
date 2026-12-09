// Chart renderers. Each takes a figure record and returns HTML; SVG charts register a draw
// function that runs at the container's real width (see mount()).
import { D, entHash } from './data.js'
import { esc, isVal, num, pct, srcNote, tip, val, valText, ticks } from './fmt.js'

const isNum = (x) => typeof x === 'number' && isFinite(x)
const v = (rec) => (isVal(rec) && isNum(rec.v) ? rec.v : null)

// ---------- colour ----------
const CAT = (i) => `var(--s${(i % 8) + 1})`

function role(key) {
  if (/not-measured|no-survey|^other$|too-early|^0$/.test(key)) return 'na'
  if (/decreas|declin|negative|displac|widens|very-low|^low-|unlikely/.test(key)) return 'neg'
  if (/increas|grow|positive|creat|narrows|high-importance/.test(key)) return 'pos'
  if (/stable|remain|within|medium|neutral/.test(key)) return 'mid'
  return null
}

// Series colours: ordered scales (decrease … increase) get the diverging pair, otherwise
// categorical slots in series order. Colour follows the series key, never its rank.
export function seriesColours(series) {
  const keys = series.map((s) => s.key)
  const roles = keys.map(role)
  const out = {}
  const ordered = roles.filter((r) => r && r !== 'na').length >= 2 && roles.every((r) => r) && roles.includes('neg') && roles.includes('pos')
  if (ordered) {
    const negs = keys.filter((k, i) => roles[i] === 'neg')
    const poss = keys.filter((k, i) => roles[i] === 'pos')
    const shade = (base, i, n) => (n === 1 ? base : `color-mix(in oklab, ${base} ${Math.round(100 - (55 * i) / (n - 1))}%, var(--surface))`)
    negs.forEach((k, i) => (out[k] = shade('var(--neg)', i, negs.length)))
    poss.forEach((k, i) => (out[k] = shade('var(--pos)', poss.length - 1 - i, poss.length)))
    keys.forEach((k, i) => {
      if (roles[i] === 'mid') out[k] = 'var(--mid)'
      if (roles[i] === 'na') out[k] = 'var(--na)'
    })
    return out
  }
  keys.forEach((k, i) => (out[k] = CAT(i)))
  return out
}

const inkOn = (colour) => (/--s4|--mid|--na|--s5|--s3|--s2|color-mix/.test(colour) ? 'ink-dark' : 'ink-light')

// ---------- shared pieces ----------
const seriesLabel = (fig, key) => (fig.series || []).find((s) => s.key === key)?.label ?? (fig.columns || []).find((c) => c.key === key)?.label ?? key

function rowLabel(r, o) {
  const label = r.label
  if (r.entity && D.ent.has(r.entity)) return `<a href="#${entHash(r.entity)}">${esc(label)}</a>`
  return esc(label)
}
const isHl = (r, o) => o.hl && (r.entity === o.hl || r.label === o.hl)

function legend(items) {
  if (!items.length) return ''
  return `<ul class="legend">${items.map(([label, colour, shape = 'sq']) => `<li><i class="key key-${shape}" style="--c:${colour}"></i>${esc(label)}</li>`).join('')}</ul>`
}

function axisRow(min, max, unit, cols, n = 5) {
  const t = ticks(min, max, n)
  const u = unit === '%' ? '%' : ''
  return `<div class="r axis" style="--cols:${cols}"><div></div><div class="rt">${t
    .map((x) => `<span style="left:${pct(((x - min) / (max - min)) * 100)}">${esc(num(x))}${u}</span>`)
    .join('')}</div>${'<div class="rv"></div>'.repeat(Math.max(0, cols.split(' ').length - 2))}</div>`
}

// Rows grouped under headings when the row's group changes.
function grouped(rows, keyOf, render) {
  let last
  let out = ''
  for (const r of rows) {
    const g = keyOf(r)
    if (g && g !== last) out += `<div class="grp">${esc(g)}</div>`
    last = g
    out += render(r)
  }
  return out
}

function byPanel(rows) {
  const panels = []
  for (const r of rows) {
    const p = r.panel ?? ''
    let e = panels.find((x) => x.name === p)
    if (!e) panels.push((e = { name: p, rows: [] }))
    e.rows.push(r)
  }
  return panels
}

// Rows whose values sit under named panels become one virtual row per panel.
function unpanel(fig) {
  const names = []
  for (const r of fig.rows) for (const p of Object.keys(r.panels || {})) if (!names.includes(p)) names.push(p)
  const out = []
  for (const p of names) for (const r of fig.rows) if (r.panels?.[p]) out.push({ ...r, panel: p, values: r.panels[p] })
  return out
}

function filterBox(n) {
  return n > 30 ? `<div class="rowfilter"><label>Filter rows <input type="search" class="rf" placeholder="Type a name" spellcheck="false"></label></div>` : ''
}

// ---------- bars ----------
function barTrack(x0, x1, colour, tipText, cls = '') {
  const a = Math.min(x0, x1)
  const w = Math.abs(x1 - x0)
  const neg = x1 < x0
  return `<i class="bar ${neg ? 'neg' : ''} ${cls}" style="left:${pct(a)};width:${pct(w)};background:${colour}" data-tip="${tipText}"></i>`
}

// The global benchmark of a row, drawn as the report draws it: an open diamond.
function markTrack(P, r, fig, key, unit) {
  const rec = r.values?.[key]
  if (v(rec) === null) return ''
  return `<b class="mark" style="left:${pct(P(rec.v))}" data-tip="${tip(valText(rec, unit), `${r.label}: ${seriesLabel(fig, key)}`, srcNote(rec))}"></b>`
}

function kBar(fig, o) {
  const c = fig.chart
  const S = fig.series || []
  const key = c.value || S[0].key
  const extra = S.filter((s) => s.key !== key && !s.nocol)
  const vals = fig.rows.flatMap((r) => [v(r.values?.[key]), c.marker ? v(r.values?.[c.marker]) : null]).filter(isNum)
  const min = Math.min(c.min ?? 0, 0, ...vals)
  const max = Math.max(c.max ?? 0, ...vals)
  const P = (x) => ((x - min) / (max - min)) * 100
  const catKey = c.category_key
  const cats = c.categories || []
  // One series: one colour, except that declines take the warm pole when the axis crosses zero.
  const colourOf = (r) => (catKey ? CAT(cats.indexOf(r[catKey])) : min < 0 && v(r.values?.[key]) < 0 ? 'var(--neg)' : 'var(--one)')
  const cols = `minmax(9em,17em) minmax(0,1fr) 4.2em${' 4.2em'.repeat(extra.length)}`
  const head = extra.length
    ? `<div class="r head" style="--cols:${cols}"><div></div><div></div><div class="rv">${esc(seriesLabel(fig, key))}</div>${extra.map((s) => `<div class="rv">${esc(s.label)}</div>`).join('')}</div>`
    : ''
  const row = (r) => {
    const rec = r.values?.[key]
    const x = v(rec)
    const hl = isHl(r, o) || (c.highlight && r.label === c.highlight)
    return `<div class="r ${hl ? 'hl' : ''}" style="--cols:${cols}" data-label="${esc(r.label)}">
      <div class="rl">${rowLabel(r, o)}</div>
      <div class="rt">${x === null ? '' : barTrack(P(0), P(x), colourOf(r), tip(valText(rec, c.unit), r.label, srcNote(rec)), rec.src)}${c.marker ? markTrack(P, r, fig, c.marker, c.unit) : ''}</div>
      <div class="rv">${val(rec, c.unit, r.label)}</div>
      ${extra.map((s) => `<div class="rv">${val(r.values?.[s.key], s.key === 'pairs' ? '' : c.unit, `${r.label}: ${s.label}`)}</div>`).join('')}
    </div>`
  }
  const body = byPanel(fig.rows)
    .map((p) => `${p.name ? `<h4 class="panel">${esc(p.name)}</h4>` : ''}<div class="rows">${head}${grouped(p.rows, (r) => (c.nogroup ? '' : r.group || (catKey ? r[catKey] : '')), row)}${axisRow(min, max, c.unit, cols)}</div>`)
    .join('')
  const markLeg = c.marker ? [[seriesLabel(fig, c.marker), 'var(--ink)', 'diamond']] : []
  const leg = catKey ? legend(cats.map((k, i) => [k, CAT(i)]).concat(markLeg)) : c.marker ? legend([[seriesLabel(fig, key), 'var(--one)'], ...markLeg]) : ''
  return leg + filterBox(fig.rows.length) + body
}

function kDiverging(fig, o, rows = fig.rows) {
  const c = fig.chart
  const S = fig.series
  const L = S.filter((s) => s.side === 'left')
  const R = S.filter((s) => s.side === 'right')
  const dot = c.dot
  const colKeys = S.filter((s) => !s.side && s.key !== dot).map((s) => s.key)
  const col = seriesColours([...L, ...R])
  const all = rows.flatMap((r) => [...L, ...R].map((s) => v(r.values?.[s.key])).concat(c.marker ? [v(r.values?.[c.marker])] : [])).filter(isNum)
  const min = c.min ?? -Math.max(...all)
  const max = c.max ?? Math.max(...all)
  const P = (x) => ((x - min) / (max - min)) * 100
  const shown = [...L, ...R, ...(dot ? [S.find((s) => s.key === dot)] : []), ...colKeys.map((k) => S.find((s) => s.key === k))]
  const cols = `minmax(9em,17em) minmax(0,1fr)${' 4.2em'.repeat(shown.length)}`
  const head = `<div class="r head" style="--cols:${cols}"><div></div><div></div>${shown.map((s) => `<div class="rv">${esc(s.label)}</div>`).join('')}</div>`
  const row = (r) => {
    let x = 0
    let bars = ''
    for (const s of L) {
      const rec = r.values?.[s.key]
      const m = v(rec)
      if (m === null) continue
      bars += barTrack(P(-x), P(-x - Math.abs(m)), col[s.key], tip(valText(rec, c.unit), `${r.label}: ${s.label}`, srcNote(rec)), rec.src)
      x += Math.abs(m)
    }
    x = 0
    for (const s of R) {
      const rec = r.values?.[s.key]
      const m = v(rec)
      if (m === null) continue
      bars += barTrack(P(x), P(x + m), col[s.key], tip(valText(rec, c.unit), `${r.label}: ${s.label}`, srcNote(rec)), rec.src)
      x += m
    }
    const d = dot ? r.values?.[dot] : null
    if (v(d) !== null) bars += c.dot_style === 'line' ? `<b class="netline" style="left:${pct(P(d.v))}" data-tip="${tip(valText(d, c.unit), `${r.label}: ${seriesLabel(fig, dot)}`, srcNote(d))}"></b>` : `<b class="dot" style="left:${pct(P(d.v))}" data-tip="${tip(valText(d, c.unit), `${r.label}: ${seriesLabel(fig, dot)}`, srcNote(d))}"></b>`
    if (c.marker) bars += markTrack(P, r, fig, c.marker, c.unit)
    return `<div class="r ${isHl(r, o) ? 'hl' : ''}" style="--cols:${cols}" data-label="${esc(r.label)}">
      <div class="rl">${rowLabel(r, o)}</div><div class="rt"><span class="zero" style="left:${pct(P(0))}"></span>${bars}</div>
      ${shown.map((s) => `<div class="rv">${val(r.values?.[s.key], c.unit, `${r.label}: ${s.label}`)}</div>`).join('')}
    </div>`
  }
  const leg = legend([...L, ...R].map((s) => [s.label, col[s.key]]).concat(dot ? [[seriesLabel(fig, dot), 'var(--ink)', c.dot_style === 'line' ? 'tick' : 'dot']] : [], c.marker ? [[seriesLabel(fig, c.marker), 'var(--ink)', 'diamond']] : []))
  const body = byPanel(rows)
    .map((p) => `${p.name ? `<h4 class="panel">${esc(p.name)}</h4>` : ''}<div class="rows">${head}${grouped(p.rows, (r) => r.group, row)}${axisRow(min, max, c.unit, cols)}</div>`)
    .join('')
  return leg + filterBox(rows.length) + body
}

// Several series per row as thin bars stacked within the row (column charts drawn sideways).
function kMulti(fig, o) {
  const c = fig.chart
  const S = (fig.series || []).filter((s) => !s.column)
  const col = seriesColours(S)
  const vals = fig.rows.flatMap((r) => S.map((s) => v(r.values?.[s.key]))).filter(isNum)
  const min = Math.min(c.min ?? 0, 0, ...vals)
  const max = Math.max(c.max ?? 0, ...vals)
  const P = (x) => ((x - min) / (max - min)) * 100
  const matrix = c.matrix
  const cols = 'minmax(9em,20em) minmax(0,1fr) 4.2em'
  const row = (r) => {
    const members = r.families || r.categories || []
    const glyph = matrix
      ? `<span class="matrix" aria-hidden="true">${matrix.map((m) => `<i class="${members.includes(m) ? 'on' : ''}" title=""></i>`).join('')}</span>`
      : ''
    const lines = S.map((s) => {
      const rec = r.values?.[s.key]
      const x = v(rec)
      return `<div class="sub"><div class="rt thin">${x === null ? '' : barTrack(P(0), P(x), col[s.key], tip(valText(rec, c.unit), `${r.label}: ${s.label}`, srcNote(rec)), rec.src)}</div><div class="rv">${val(rec, c.unit, `${r.label}: ${s.label}`)}</div></div>`
    }).join('')
    const label = r.entities && !r.entity ? r.entities.map((id, i) => (D.ent.has(id) ? `<a href="#${entHash(id)}">${esc(D.ent.get(id).name)}</a>` : esc(members[i] || id))).join(' + ') : rowLabel(r, o)
    return `<div class="r multi ${isHl(r, o) || (o.hl && r.entities?.includes(o.hl)) ? 'hl' : ''}" style="--cols:${cols}" data-label="${esc(r.label)}">
      <div class="rl">${glyph}<span>${label}</span></div><div class="subs">${lines}</div></div>`
  }
  const extra = fig.extra?.rows
    ? `<h4 class="panel">${esc(fig.extra.title)}</h4><table class="mini"><tbody>${fig.extra.rows.map((r) => `<tr><th scope="row">${esc(r.label)}</th>${Object.values(r.values).map((x) => `<td>${val(x, c.unit, r.label)}</td>`).join('')}</tr>`).join('')}</tbody></table>`
    : ''
  const matrixKey = matrix ? `<p class="matrix-key"><span class="matrix" aria-hidden="true">${matrix.map(() => '<i class="on"></i>').join('')}</span> Squares, left to right: ${esc(matrix.join(', '))}. A filled square means the combination includes it.</p>` : ''
  return (S.length > 1 ? legend(S.map((s) => [s.label, col[s.key]])) : '') + matrixKey + filterBox(fig.rows.length) + `<div class="rows">${grouped(fig.rows, (r) => r.group, row)}</div>` + extra
}

// ---------- stacked ----------
function kStacked(fig, o, rows = fig.rows) {
  const c = fig.chart
  const colKeys = c.columns || []
  const S = (fig.series || []).filter((s) => !colKeys.includes(s.key))
  const col = seriesColours(S)
  const sums = rows.map((r) => S.reduce((a, s) => a + (v(r.values?.[s.key]) || 0), 0))
  const total = c.max === 100 && Math.max(...sums) <= 101 ? 100 : Math.max(...sums)
  const cols = `minmax(9em,17em) minmax(0,1fr)${' 4.2em'.repeat(colKeys.length)}`
  const head = colKeys.length ? `<div class="r head" style="--cols:${cols}"><div></div><div></div>${colKeys.map((k) => `<div class="rv">${esc(seriesLabel(fig, k))}</div>`).join('')}</div>` : ''
  const row = (r) => {
    const segs = S.map((s) => {
      const rec = r.values?.[s.key]
      const x = v(rec)
      if (!x) return ''
      return `<i class="seg ${rec.src} ${inkOn(col[s.key])}" style="flex:0 1 ${pct((x / total) * 100)};background:${col[s.key]}" data-tip="${tip(valText(rec, c.unit), `${r.label}: ${s.label}`, srcNote(rec))}"><span>${esc(valText(rec, c.unit))}</span></i>`
    }).join('')
    const hl = isHl(r, o) || (c.highlight && r.label === c.highlight)
    return `<div class="r ${hl ? 'hl' : ''}" style="--cols:${cols}" data-label="${esc(r.label)}"><div class="rl">${rowLabel(r, o)}</div><div class="rt stack">${segs}</div>${colKeys.map((k) => `<div class="rv">${val(r.values?.[k], c.unit, `${r.label}: ${seriesLabel(fig, k)}`)}</div>`).join('')}</div>`
  }
  const body = byPanel(rows)
    .map((p) => `${p.name ? `<h4 class="panel">${esc(p.name)}</h4>` : ''}<div class="rows">${head}${grouped(p.rows, (r) => r.block || r.group, row)}</div>`)
    .join('')
  const unitNote = total !== 100 ? `<p class="site-note">Bar length shows the number of ${esc(c.unit || 'items')}; the longest bar is ${esc(num(+total.toFixed(2)))}.</p>` : ''
  return legend(S.map((s) => [s.code && s.code !== s.label ? `${s.code}. ${s.label}` : s.label, col[s.key]])) + filterBox(rows.length) + body + unitNote
}

function kWaffle(fig, o) {
  const c = fig.chart
  const key = fig.series[0].key
  const recs = fig.rows.map((r) => r.values[key])
  const ints = recs.every((r) => Number.isInteger(r.v))
  const sum = recs.reduce((a, r) => a + r.v, 0)
  if (!ints || sum !== 100) return kStacked({ ...fig, series: fig.rows.map((r, i) => ({ key: 'k' + i, label: r.label })), rows: [{ label: '', values: Object.fromEntries(recs.map((r, i) => ['k' + i, r])) }] }, o)
  const S = fig.rows.map((r, i) => ({ key: 'k' + i, label: r.label }))
  const col = seriesColours(S)
  const cells = []
  fig.rows.forEach((r, i) => {
    for (let n = 0; n < r.values[key].v; n++) cells.push(`<i style="background:${col['k' + i]}" data-tip="${tip(valText(r.values[key], c.unit), r.label, 'One square is 1%.')}"></i>`)
  })
  const list = fig.rows.map((r, i) => `<li><i class="key key-sq" style="--c:${col['k' + i]}"></i><span class="wl">${esc(r.label)}</span>${val(r.values[key], c.unit, r.label)}</li>`).join('')
  return `<div class="waffle-wrap"><div class="waffle" role="img" aria-label="100 squares, one per percentage point">${cells.join('')}</div><ul class="legend col">${list}</ul></div>`
}

// ---------- heatmap ----------
function heatColour(c, x) {
  if (c.scale === 'diverging') {
    const mid = c.mid ?? 0
    if (x >= mid) return `color-mix(in oklab, var(--pos) ${Math.round(((x - mid) / (c.max - mid)) * 100)}%, var(--midfill))`
    return `color-mix(in oklab, var(--neg) ${Math.round(((mid - x) / (mid - c.min)) * 100)}%, var(--midfill))`
  }
  return `color-mix(in oklab, var(--seq-hi) ${Math.round(((x - c.min) / (c.max - c.min)) * 100)}%, var(--seq-lo))`
}
const heatInk = (c, x) => {
  const t = c.scale === 'diverging' ? Math.abs(x - (c.mid ?? 0)) / Math.max(c.max - (c.mid ?? 0), (c.mid ?? 0) - c.min) : (x - c.min) / (c.max - c.min)
  return t > 0.55 ? 'ink-light' : 'ink-dark'
}

function kHeatmap(fig, o) {
  const c = fig.chart
  const C = fig.columns
  const allPrinted = fig.rows.every((r) => Object.values(r.values).every((x) => x.src === 'printed'))
  const numbered = C.length > 12
  const showNums = allPrinted
  const head = C.map((col, i) => {
    const lab = numbered ? String(col.number ?? i + 1) : col.label
    const hl = o.hl && col.entity === o.hl
    return `<th scope="col" class="${numbered ? 'num' : 'vert'} ${hl ? 'hl' : ''}" data-tip="${tip(col.label)}">${col.entity && D.ent.has(col.entity) ? `<a href="#${entHash(col.entity)}">${esc(lab)}</a>` : `<span>${esc(lab)}</span>`}</th>`
  }).join('')
  const body = fig.rows
    .map((r) => {
      const cells = C.map((col) => {
        const rec = r.values[col.key]
        if (!isVal(rec)) return '<td class="empty"></td>'
        const hl = o.hl && col.entity === o.hl
        return `<td class="${heatInk(c, rec.v)} ${rec.src} ${hl ? 'hlc' : ''}" style="background:${heatColour(c, rec.v)}" data-tip="${tip(valText(rec, c.unit), `${r.label} · ${col.label}`, srcNote(rec))}">${showNums ? esc(valText(rec, c.unit)) : ''}</td>`
      }).join('')
      return `<tr class="${isHl(r, o) ? 'hl' : ''}" data-label="${esc(r.label)}"><th scope="row">${rowLabel(r, o)}</th>${cells}</tr>`
    })
    .join('')
  const stops = c.legend || [c.min, c.max]
  const grad = c.scale === 'diverging' ? 'linear-gradient(90deg,var(--neg),var(--midfill),var(--pos))' : 'linear-gradient(90deg,var(--seq-lo),var(--seq-hi))'
  const scale = `<div class="scale"><div class="ramp-w"><span class="ramp" style="background:${grad}"></span><span class="stops">${stops.map((s) => `<span>${esc(num(s))}${c.unit === '%' ? '%' : ''}</span>`).join('')}</span></div><span class="scale-u">${esc(c.unit === '%' ? 'Colour scale (%)' : `Colour scale (${c.unit})`)}</span></div>`
  const key = numbered
    ? `<details class="colkey"><summary>Column numbers</summary><ol>${C.map((col) => `<li value="${esc(col.number ?? '')}">${col.entity && D.ent.has(col.entity) ? `<a href="#${entHash(col.entity)}">${esc(col.label)}</a>` : esc(col.label)}</li>`).join('')}</ol></details>`
    : ''
  return `${scale}${filterBox(fig.rows.length)}<div class="scroll"><table class="heat ${numbered ? 'dense' : ''}"><thead><tr><th></th>${head}</tr></thead><tbody>${body}</tbody></table></div>${key}`
}

// ---------- dots ----------
function kDots(fig, o) {
  const c = fig.chart
  const kind = c.kind
  let S = (fig.series || []).filter((s) => !s.column && s.key !== c.marker)
  const col = kind === 'dumbbell' ? { [S[0].key]: 'var(--s2)', [S[1]?.key]: 'var(--s1)' } : seriesColours(S)
  if (c.highlight) col[c.highlight] = 'var(--ink)'
  const vals = fig.rows.flatMap((r) => S.map((s) => v(r.values?.[s.key])).concat(c.marker ? [v(r.values?.[c.marker])] : [])).filter(isNum)
  const medians = (fig.medians || []).map((m) => v(m.value)).filter(isNum)
  let min = c.min ?? Math.min(0, ...vals)
  let max = c.max ?? Math.max(...vals, ...medians)
  if (min === max) max = min + 1
  const P = (x) => ((x - min) / (max - min)) * 100
  const MS = c.marker ? [(fig.series || []).find((s) => s.key === c.marker)] : []
  const cols = `minmax(9em,17em) minmax(0,1fr)${' 4.2em'.repeat(S.length + MS.length)}`
  const head = S.length > 1 ? `<div class="r head" style="--cols:${cols}"><div></div><div></div>${[...S, ...MS].map((s) => `<div class="rv">${esc(s.label)}</div>`).join('')}</div>` : ''
  const row = (r) => {
    const xs = S.map((s) => [s, r.values?.[s.key]]).filter(([, rec]) => v(rec) !== null)
    let line = ''
    if (kind === 'dumbbell' && xs.length === 2) {
      const a = P(xs[0][1].v)
      const b = P(xs[1][1].v)
      line = `<span class="link" style="left:${pct(Math.min(a, b))};width:${pct(Math.abs(a - b))}"></span>`
    }
    const med = (fig.medians || []).find((m) => m.panel === r.panel && m.group === r.group)
    const medMark = med && v(med.value) !== null ? `<span class="median" style="left:${pct(P(med.value.v))}"></span>` : ''
    const dots = xs.map(([s, rec]) => `<b class="dot ${s.key === c.highlight ? 'big' : ''}" style="left:${pct(P(rec.v))};--c:${col[s.key]}" data-tip="${tip(valText(rec, c.unit), `${r.label}: ${s.label}`, srcNote(rec))}"></b>`).join('')
    const origins = r.origins ? `<div class="origins">Main origin industries: ${r.origins.map((x) => `${esc(x.industry)} ${val(x.share, '%', `${r.label} ← ${x.industry}`)}`).join(', ')}</div>` : ''
    const mk = c.marker ? markTrack(P, r, fig, c.marker, c.unit) : ''
    return `<div class="r ${isHl(r, o) ? 'hl' : ''}" style="--cols:${cols}" data-label="${esc(r.label)}"><div class="rl">${rowLabel(r, o)}${origins}</div><div class="rt">${medMark}${line}${mk}${dots}</div>${[...S, ...MS].map((s) => `<div class="rv">${val(r.values?.[s.key], c.unit === 'rank' ? '' : c.unit, `${r.label}: ${s.label}`)}</div>`).join('')}</div>`
  }
  const leg = S.length > 1 || MS.length ? legend(S.map((s) => [s.label, col[s.key], 'dot']).concat(MS.map((s) => [s.label, 'var(--ink)', 'diamond']))) : ''
  const medLeg = fig.medians ? legend([['Median of all jobs in the group (printed in the report)', 'var(--ink)', 'tick']]) : ''
  const body = byPanel(fig.rows)
    .map((p) => {
      const meds = (fig.medians || []).filter((m) => (m.panel ?? '') === p.name)
      return `${p.name ? `<h4 class="panel">${esc(p.name)}</h4>` : ''}<div class="rows">${head}${grouped(p.rows, (r) => {
        if (!r.group) return ''
        const m = meds.find((x) => x.group === r.group)
        return m ? `${r.group} · median ${valText(m.value, '')}` : r.group
      }, row)}${axisRow(min, max, c.unit === 'rank' ? '' : c.unit, cols)}</div>`
    })
    .join('')
  const xl = c.x_label ? `<p class="axis-title">${esc(c.x_label)}</p>` : ''
  return leg + medLeg + filterBox(fig.rows.length) + body + xl
}

// ---------- SVG charts ----------
const DRAW = new Map()
let drawSeq = 0
function svgBox(draw, cls = '', h = '') {
  const id = 'd' + ++drawSeq
  DRAW.set(id, draw)
  return `<div class="svgbox ${cls}" data-draw="${id}" ${h ? `style="height:${h}"` : ''}></div>`
}

export function mount(root) {
  for (const el of root.querySelectorAll('[data-draw]')) {
    const draw = DRAW.get(el.dataset.draw)
    if (!draw) continue
    let lastW = 0
    const run = () => {
      const W = Math.round(el.clientWidth)
      if (!W || W === lastW) return
      lastW = W
      el.innerHTML = draw(W)
    }
    const ro = new ResizeObserver(run)
    ro.observe(el)
    run()
  }
}

function axisSvg(x0, x1, y0, y1, X, Y, xt, yt, unit) {
  const u = unit === '%' ? '%' : ''
  let s = ''
  for (const t of yt) s += `<line class="grid" x1="${x0}" x2="${x1}" y1="${Y(t)}" y2="${Y(t)}"/><text class="tick" x="${x0 - 6}" y="${Y(t) + 4}" text-anchor="end">${esc(num(t))}${u}</text>`
  for (const t of xt) s += `<text class="tick" x="${X(t)}" y="${y0 + 18}" text-anchor="middle">${esc(num(t))}${u}</text>`
  s += `<line class="base" x1="${x0}" x2="${x1}" y1="${y0}" y2="${y0}"/>`
  return s
}

// Greedy label placement: try right, left, above, below; skip a label that would collide.
function placeLabels(points, W, H, box) {
  const placed = []
  const out = []
  const hit = (a) => placed.some((b) => a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y)
  for (const p of points) {
    const w = p.label.length * 6.6 + 4
    const h = 15
    const opts = [
      [p.x + 7, p.y - 7, 'start'],
      [p.x - 7 - w, p.y - 7, 'end'],
      [p.x - w / 2, p.y - 22, 'middle'],
      [p.x - w / 2, p.y + 8, 'middle'],
    ]
    for (const [x, y, anchor] of opts) {
      const r = { x, y, w, h }
      if (x < box.x0 - 40 || x + w > W - 2 || y < 0 || y + h > box.y0 + 4) continue
      if (hit(r) || points.some((q) => q !== p && Math.hypot(q.x - (x + w / 2), q.y - (y + h / 2)) < 6)) continue
      placed.push(r)
      const tx = anchor === 'start' ? x : anchor === 'end' ? x + w : x + w / 2
      out.push({ ...p, tx, ty: y + 11, anchor })
      break
    }
  }
  return out
}

function scatterAxes(c, fig) {
  const ax = (k) => {
    const def = c[k]
    if (def && typeof def === 'object') return { key: k, min: def.min, max: def.max, label: def.label }
    const key = def || k
    return { key, min: c[k + 'min'], max: c[k + 'max'], label: seriesLabel(fig, key) }
  }
  return [ax('x'), ax('y')]
}

function kScatter(fig, o) {
  const c = fig.chart
  const [AX, AY] = scatterAxes(c, fig)
  const gKey = c.category_key || 'group'
  const groups = c.categories || fig.groups || [...new Set(fig.rows.map((r) => r[gKey]).filter(Boolean))]
  const gcol = (r) => (groups.length && r[gKey] ? CAT(groups.indexOf(r[gKey])) : 'var(--one)')
  const panels = byPanel(fig.rows)
  const draw = (rows) => (W) => {
    const H = Math.round(Math.min(Math.max(W * 0.72, 300), 560))
    const m = { l: 46, r: 12, t: 12, b: 36 }
    const X = (x) => m.l + ((x - AX.min) / (AX.max - AX.min)) * (W - m.l - m.r)
    const Y = (y) => H - m.b - ((y - AY.min) / (AY.max - AY.min)) * (H - m.t - m.b)
    const xt = ticks(AX.min, AX.max, W < 520 ? 4 : 6)
    const yt = ticks(AY.min, AY.max, 5)
    let s = axisSvg(m.l, W - m.r, H - m.b, m.t, X, Y, xt, yt, c.unit)
    if (c.diagonal) {
      const lo = Math.max(AX.min, AY.min)
      const hi = Math.min(AX.max, AY.max)
      s += `<line class="ref" x1="${X(lo)}" y1="${Y(lo)}" x2="${X(hi)}" y2="${Y(hi)}"/>`
    }
    if (c.median_lines) {
      s += `<line class="ref" x1="${X(c.median_lines.x)}" x2="${X(c.median_lines.x)}" y1="${m.t}" y2="${H - m.b}"/><line class="ref" x1="${m.l}" x2="${W - m.r}" y1="${Y(c.median_lines.y)}" y2="${Y(c.median_lines.y)}"/>`
    }
    if (AX.min < 0 && AX.max > 0) s += `<line class="zero" x1="${X(0)}" x2="${X(0)}" y1="${m.t}" y2="${H - m.b}"/>`
    if (AY.min < 0 && AY.max > 0) s += `<line class="zero" x1="${m.l}" x2="${W - m.r}" y1="${Y(0)}" y2="${Y(0)}"/>`
    const pts = rows
      .filter((r) => v(r.values?.[AX.key]) !== null && v(r.values?.[AY.key]) !== null)
      .map((r) => ({ r, x: X(r.values[AX.key].v), y: Y(r.values[AY.key].v), label: r.label, hl: isHl(r, o) }))
    pts.sort((a, b) => b.hl - a.hl)
    const labels = placeLabels(pts, W, H, { x0: m.l, y0: H - m.b })
    for (const p of [...pts].reverse()) {
      const rx = p.r.values[AX.key]
      const ry = p.r.values[AY.key]
      const t = tip(`${valText(rx, c.unit)}, ${valText(ry, c.unit)}`, p.label, `${AX.label}: ${valText(rx, c.unit)}`, `${AY.label}: ${valText(ry, c.unit)}`, rx.src === 'measured' ? 'Position measured from the chart geometry; not printed in the report.' : '')
      const link = p.r.entity && D.ent.has(p.r.entity) ? `#${entHash(p.r.entity)}` : ''
      s += `<g class="pt ${p.hl ? 'hl' : ''}" data-tip="${t}" ${link ? `data-href="${link}"` : ''}><circle class="hit" cx="${p.x}" cy="${p.y}" r="12"/><circle class="mk" cx="${p.x}" cy="${p.y}" r="${p.hl ? 7 : 5}" style="fill:${gcol(p.r)}"/></g>`
    }
    for (const l of labels) s += `<text class="plabel ${l.hl ? 'hl' : ''}" x="${l.tx}" y="${l.ty}" text-anchor="${l.anchor}">${esc(l.label)}</text>`
    return `<svg width="${W}" height="${H}" role="img" aria-label="Scatter chart">${s}</svg>`
  }
  const leg = groups.length ? legend(groups.map((g, i) => [g, CAT(i), 'dot'])) : ''
  const titles = `<p class="axis-title">Across: ${esc(AX.label)}<br>Up: ${esc(AY.label)}</p>`
  const refNote = [c.diagonal ? 'The grey diagonal marks equal values on both axes.' : '', c.median_lines ? 'Grey lines mark the medians drawn in the report’s chart (positions measured).' : '', c.trendline ? 'The report’s chart also draws a trend line. It is not redrawn here because the report does not print its values.' : ''].filter(Boolean).join(' ')
  const extra = fig.extra?.items ? `<p class="site-note">${esc(fig.extra.title)} ${fig.extra.items.map((i) => (i.entity && D.ent.has(i.entity) ? `<a href="#${entHash(i.entity)}">${esc(i.label)}</a>` : esc(i.label))).join(', ')}</p>` : ''
  const body = panels.map((p) => `${p.name ? `<h4 class="panel">${esc(p.name)}</h4>` : ''}${svgBox(draw(p.rows), 'scatter')}`).join('')
  return leg + titles + `<div class="${panels.length > 1 ? 'panels' : ''}">${body}</div>` + (refNote ? `<p class="site-note">${refNote}</p>` : '') + extra
}

function kRadar(fig, o) {
  const c = fig.chart
  const A = c.axes
  const all = fig.rows.flatMap((r) => A.map((a) => v(r.values[a.key]))).filter(isNum)
  const rmin = Math.min(0, ...all)
  const rmax = Math.max(...all)
  const radar = (r, size, labels) => {
    const cx = size / 2
    const cy = size / 2 + (labels ? 4 : 0)
    const R = size / 2 - (labels ? 62 : 6)
    const rad = (x) => ((x - rmin) / (rmax - rmin)) * R
    const ang = (i) => -Math.PI / 2 + (i * 2 * Math.PI) / A.length
    const pt = (i, x) => [cx + Math.cos(ang(i)) * rad(x), cy + Math.sin(ang(i)) * rad(x)]
    let s = `<circle class="ring" cx="${cx}" cy="${cy}" r="${R}"/><circle class="ring0" cx="${cx}" cy="${cy}" r="${rad(0)}"/>`
    A.forEach((a, i) => {
      const [x, y] = pt(i, rmax)
      s += `<line class="spoke" x1="${cx}" y1="${cy}" x2="${x}" y2="${y}"/>`
      if (labels) {
        const [lx, ly] = [cx + Math.cos(ang(i)) * (R + 16), cy + Math.sin(ang(i)) * (R + 16)]
        s += `<text class="tick" x="${lx}" y="${ly + 4}" text-anchor="${Math.abs(lx - cx) < 4 ? 'middle' : lx > cx ? 'start' : 'end'}">${esc(a.label)}</text>`
      }
    })
    if (r) {
      const poly = A.map((a, i) => pt(i, r.values[a.key].v).join(',')).join(' ')
      s += `<polygon class="area" points="${poly}"/>`
    }
    return `<svg width="${size}" height="${size + (labels ? 8 : 0)}" viewBox="0 0 ${size} ${size + (labels ? 8 : 0)}">${s}</svg>`
  }
  const key = `<div class="radar-key">${radar(null, 260, true)}<p class="site-note">Each shape plots one industry’s five values (percentage points). The inner ring is zero; the outer ring is ${esc(num(rmax))}. Hover a shape for its values; all values are in the table view.</p></div>`
  const cell = (r) => {
    const t = tip(r.label, ...A.map((a) => `${a.label}: ${valText(r.values[a.key], c.unit)}`))
    return `<figure class="radar-cell ${isHl(r, o) ? 'hl' : ''}" data-tip="${t}" tabindex="0">${radar(r, 120, false)}<figcaption>${rowLabel(r, o)}</figcaption></figure>`
  }
  const groups = fig.groups || ['']
  return key + groups.map((g) => `<h4 class="panel">${esc(g)}</h4><div class="radar-grid">${fig.rows.filter((r) => (r.group || '') === g).map(cell).join('')}</div>`).join('')
}

function kLine(fig, o) {
  const c = fig.chart
  const S = fig.series || []
  const col = seriesColours(S)
  let lines // [{key,label,colour,pts:[{x,y,rec?,xl}] , end?}]
  let xcat = null
  if (fig.rows[0].points) {
    lines = fig.rows.map((r, i) => ({ key: r.key, label: S.find((s) => s.key === r.key)?.label || r.label, colour: col[r.key] || CAT(i), pts: r.points.map(([x, y]) => ({ x, y })), end: r.end }))
  } else {
    xcat = fig.rows.map((r) => r.label)
    lines = S.map((s) => ({ key: s.key, label: s.label, colour: col[s.key], pts: fig.rows.map((r, i) => ({ x: i, y: r.values[s.key]?.v, rec: r.values[s.key], xl: r.label })).filter((p) => isNum(p.y)) }))
  }
  const xs = lines.flatMap((l) => l.pts.map((p) => p.x))
  const ys = lines.flatMap((l) => l.pts.map((p) => p.y))
  const x0 = Math.min(...xs)
  const x1 = Math.max(...xs)
  const y0 = c.min ?? Math.min(0, ...ys)
  const y1 = c.max ?? Math.max(...ys)
  const draw = (W) => {
    const H = Math.round(Math.min(Math.max(W * 0.5, 260), 420))
    const m = { l: 40, r: W < 520 ? 60 : 150, t: 14, b: 32 }
    const X = (x) => m.l + ((x - x0) / (x1 - x0 || 1)) * (W - m.l - m.r)
    const Y = (y) => H - m.b - ((y - y0) / (y1 - y0)) * (H - m.t - m.b)
    let s = axisSvg(m.l, W - m.r, H - m.b, m.t, X, Y, [], ticks(y0, y1, 5), c.unit)
    const xt = xcat ? xcat.map((_, i) => i) : ticks(Math.ceil(x0), Math.floor(x1), W < 520 ? 4 : 8).filter((t) => Number.isInteger(t))
    for (const t of xt) s += `<text class="tick" x="${X(t)}" y="${H - m.b + 18}" text-anchor="middle">${esc(xcat ? xcat[t] : String(t))}</text>`
    const ends = []
    for (const l of lines) {
      const d = l.pts.map((p, i) => `${i ? 'L' : 'M'}${X(p.x).toFixed(1)},${Y(p.y).toFixed(1)}`).join('')
      s += `<path class="line" d="${d}" style="stroke:${l.colour}"/>`
      for (const p of l.pts) {
        if (!p.rec) continue
        s += `<g data-tip="${tip(valText(p.rec, c.unit), `${l.label}, ${p.xl}`, srcNote(p.rec))}"><circle class="hit" cx="${X(p.x)}" cy="${Y(p.y)}" r="10"/><circle class="mk" cx="${X(p.x)}" cy="${Y(p.y)}" r="4" style="fill:${l.colour}"/></g>`
      }
      const last = l.pts[l.pts.length - 1]
      const endTxt = l.end ? valText(l.end, c.unit) : last.rec ? valText(last.rec, c.unit) : ''
      ends.push({ y: Y(last.y), x: X(last.x), label: W < 520 ? endTxt : `${l.label}  ${endTxt}`, colour: l.colour, rec: l.end })
      if (l.end) s += `<g data-tip="${tip(endTxt, `${l.label}, latest value`, srcNote(l.end))}"><circle class="hit" cx="${X(last.x)}" cy="${Y(last.y)}" r="10"/><circle class="mk" cx="${X(last.x)}" cy="${Y(last.y)}" r="4" style="fill:${l.colour}"/></g>`
    }
    ends.sort((a, b) => a.y - b.y)
    for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 15) ends[i].y = ends[i - 1].y + 15
    for (const e of ends) s += `<text class="elabel" x="${e.x + 8}" y="${e.y + 4}">${esc(e.label)}</text>`
    return `<svg width="${W}" height="${H}" role="img" aria-label="Line chart">${s}</svg>`
  }
  const note = fig.rows[0].points ? '<p class="site-note">Lines are traced from the chart geometry; only the labelled end values are printed in the report.</p>' : ''
  return legend(lines.map((l) => [l.label, l.colour, 'line'])) + svgBox(draw) + (c.x && c.x !== 'year' && c.x !== 'quarter' ? `<p class="axis-title">${esc(c.x)}</p>` : '') + note
}

function kLinePanels(fig, o) {
  const c = fig.chart
  const S = fig.series
  const col = seriesColours(S)
  const quarters = [...new Set(fig.rows.flatMap((r) => S.flatMap((s) => (r.series[s.key] || []).map((p) => p[0]))))].sort()
  const qi = (q) => quarters.indexOf(q)
  const ys = fig.rows.flatMap((r) => S.flatMap((s) => (r.series[s.key] || []).map((p) => p[1])))
  const y1 = Math.max(...ys)
  const panel = (r) => (W) => {
    const H = 170
    const m = { l: 34, r: 44, t: 10, b: 24 }
    const X = (i) => m.l + (i / (quarters.length - 1)) * (W - m.l - m.r)
    const Y = (y) => H - m.b - (y / y1) * (H - m.t - m.b)
    let s = axisSvg(m.l, W - m.r, H - m.b, m.t, X, Y, [], ticks(0, y1, 3), c.unit)
    const years = [...new Set(quarters.map((q) => q.slice(0, 4)))]
    for (const y of years.filter((_, i) => i % 2 === 0)) s += `<text class="tick" x="${X(qi(y + ' Q1'))}" y="${H - 6}" text-anchor="start">${esc(y)}</text>`
    for (const sr of S) {
      const pts = r.series[sr.key] || []
      if (!pts.length) continue
      s += `<path class="line" style="stroke:${col[sr.key]}" d="${pts.map((p, i) => `${i ? 'L' : 'M'}${X(qi(p[0])).toFixed(1)},${Y(p[1]).toFixed(1)}`).join('')}"/>`
      for (const [q, rec] of Object.entries(r.printed_points?.[sr.key] || {})) {
        if (qi(q) < 0) continue
        s += `<g data-tip="${tip(valText(rec, c.unit), `${r.label}: ${sr.label}, ${q}`, srcNote(rec))}"><circle class="hit" cx="${X(qi(q))}" cy="${Y(rec.v)}" r="10"/><circle class="mk" cx="${X(qi(q))}" cy="${Y(rec.v)}" r="4" style="fill:${col[sr.key]}"/><text class="elabel" x="${X(qi(q)) + 7}" y="${Y(rec.v) + 4}">${esc(valText(rec, c.unit))}</text></g>`
      }
    }
    return `<svg width="${W}" height="${H}">${s}</svg>`
  }
  return legend(S.map((s) => [s.label, col[s.key], 'line'])) + `<div class="panels three">${fig.rows.map((r) => `<div class="${isHl(r, o) ? 'hl' : ''}"><h4 class="panel">${rowLabel(r, o)}</h4>${svgBox(panel(r))}</div>`).join('')}</div><p class="site-note">Lines are traced from the chart geometry; only the labelled values are printed in the report.</p>`
}

function kTrendPanels(fig, o) {
  const c = fig.chart
  const panel = (r) => (W) => {
    const H = 220
    const m = { l: 36, r: 12, t: 12, b: 44 }
    const n = r.points.length
    const X = (i) => m.l + ((i + 0.5) / n) * (W - m.l - m.r)
    const Y = (y) => H - m.b - ((y - c.min) / (c.max - c.min)) * (H - m.t - m.b)
    let s = axisSvg(m.l, W - m.r, H - m.b, m.t, X, Y, [], ticks(c.min, c.max, 4), c.unit)
    const band = r.points.map((p, i) => `${X(i)},${Y(p.ci_high.v)}`).concat([...r.points].reverse().map((p, i) => `${X(n - 1 - i)},${Y(p.ci_low.v)}`))
    s += `<polygon class="band" points="${band.join(' ')}"/>`
    s += `<path class="line" style="stroke:var(--one)" d="${r.points.map((p, i) => `${i ? 'L' : 'M'}${X(i)},${Y(p.y.v)}`).join('')}"/>`
    r.points.forEach((p, i) => {
      s += `<g data-tip="${tip(valText(p.y, c.unit), `${r.label}: ${p.x}`, `Interval ${valText(p.ci_low, c.unit)} to ${valText(p.ci_high, c.unit)}`, srcNote(p.y))}"><circle class="hit" cx="${X(i)}" cy="${Y(p.y.v)}" r="12"/><circle class="mk" cx="${X(i)}" cy="${Y(p.y.v)}" r="4" style="fill:var(--one)"/></g>`
      const words = String(p.x).split(' ')
      const mid = Math.ceil(words.length / 2)
      s += `<text class="tick" x="${X(i)}" y="${H - m.b + 16}" text-anchor="middle">${esc(words.slice(0, mid).join(' '))}</text><text class="tick" x="${X(i)}" y="${H - m.b + 30}" text-anchor="middle">${esc(words.slice(mid).join(' '))}</text>`
    })
    return `<svg width="${W}" height="${H}">${s}</svg>`
  }
  return legend([[fig.series[0].label, 'var(--one)', 'line'], ['Interval band', 'var(--one)', 'band']]) + `<div class="panels">${fig.rows.map((r) => `<div><h4 class="panel">${esc(r.label)}</h4>${svgBox(panel(r))}</div>`).join('')}</div>`
}

// ---------- special forms ----------
function kSmallMultipleBars(fig, o) {
  const c = fig.chart
  const S = fig.series
  const head = `<tr><th></th>${S.map((s) => `<th scope="col"><span>${esc(s.label)}</span><span class="ref-val">Global ${val(s.global, c.unit, `${s.label}: global`)}</span></th>`).join('')}</tr>`
  let last
  const body = fig.rows
    .map((r) => {
      let g = ''
      if (r.group !== last) g = `<tr class="grp"><th colspan="${S.length + 1}">${esc(r.group)}</th></tr>`
      last = r.group
      const cells = S.map((s) => {
        const rec = r.values[s.key]
        if (!isVal(rec)) return '<td></td>'
        const ref = v(s.global)
        const diff = rec.diff_pp ? `<span class="diff">${esc(rec.diff_pp)}</span>` : ''
        return `<td class="${rec.diff_pp ? 'flag' : ''}"><span class="mbar" data-tip="${tip(valText(rec, c.unit), `${r.label}: ${s.label}`, rec.diff_pp ? `${rec.diff_pp} against the global value, as printed` : '', srcNote(rec))}"><i style="width:${pct(rec.v)}"></i>${ref !== null ? `<b style="left:${pct(ref)}"></b>` : ''}</span>${val(rec, c.unit, `${r.label}: ${s.label}`)}${diff}</td>`
      }).join('')
      return `${g}<tr class="${isHl(r, o) ? 'hl' : ''}" data-label="${esc(r.label)}"><th scope="row">${rowLabel(r, o)}</th>${cells}</tr>`
    })
    .join('')
  return `${legend([['Share of employers', 'var(--one)'], ['Global value for the factor', 'var(--ink)', 'tick']])}<div class="scroll"><table class="smb"><thead>${head}</thead><tbody>${body}</tbody></table></div><p class="site-note">Printed differences (pp) mark the values the report highlights against the global value.</p>`
}

function kDotMatrix(fig, o) {
  const c = fig.chart
  const C = fig.columns
  const key = fig.series[0].key
  const head = `<tr><th></th><th scope="col" class="numh">${esc(fig.series[0].label)}</th>${C.map((col) => `<th scope="col" class="vert ${o.hl === col.entity ? 'hl' : ''}">${D.ent.has(col.entity) ? `<a href="#${entHash(col.entity)}">${esc(col.label)}</a>` : `<span>${esc(col.label)}</span>`}</th>`).join('')}</tr>`
  const body = fig.rows
    .map((r) => {
      const rec = r.values[key]
      const cells = C.map((col) => {
        const st = r.regions?.[col.key]
        const t = st == null ? 'No dot drawn for this region' : st.above_global ? 'Highlighted: exceeds the global share' : 'Not highlighted'
        return `<td class="mx ${o.hl === col.entity ? 'hlc' : ''}" data-tip="${tip(t, `${r.label} · ${col.label}`)}">${st == null ? '' : st.above_global ? '<i class="mdot on"></i>' : '<i class="mdot"></i>'}</td>`
      }).join('')
      return `<tr data-label="${esc(r.label)}"><th scope="row">${esc(r.label)}</th><td class="barcell"><span class="mbar wide" data-tip="${tip(valText(rec, c.unit), r.label, srcNote(rec))}"><i style="width:${pct((rec.v / c.max) * 100)}"></i></span>${val(rec, c.unit, r.label)}</td>${cells}</tr>`
    })
    .join('')
  return `${legend([['Global share', 'var(--one)'], ['Region highlighted: exceeds the global share', 'var(--ink)', 'dot'], ['Region not highlighted', 'var(--ink)', 'ring']])}<div class="scroll"><table class="dmx"><thead>${head}</thead><tbody>${body}</tbody></table></div>`
}

function kHistory(fig, o) {
  const c = fig.chart
  const years = c.history_years
  const shape = (i) => ['ring', 'sq', 'dot'][i] || 'dot'
  const cols = `minmax(9em,17em) minmax(0,1fr)${' 4.2em'.repeat(years.length)}`
  const head = `<div class="r head" style="--cols:${cols}"><div></div><div></div>${years.map((y) => `<div class="rv">${esc(y)}</div>`).join('')}</div>`
  const row = (r) => {
    const marks = years
      .map((y, i) => {
        const rec = r.history?.[y]
        if (v(rec) === null) return ''
        if (i === years.length - 1) return barTrack(0, (rec.v / c.max) * 100, 'var(--one)', tip(valText(rec, c.unit), `${r.label}, ${y}`, srcNote(rec)))
        return `<b class="hmark m-${shape(i)}" style="left:${pct((rec.v / c.max) * 100)}" data-tip="${tip(valText(rec, c.unit), `${r.label}, ${y}`, srcNote(rec))}"></b>`
      })
      .join('')
    const flag = r[c.flag?.key] ? `<span class="flag-tag">${esc(c.flag.label)}</span>` : ''
    return `<div class="r" style="--cols:${cols}" data-label="${esc(r.label)}"><div class="rl">${esc(r.label)} ${flag}</div><div class="rt">${marks}</div>${years.map((y) => `<div class="rv">${val(r.history?.[y], c.unit, `${r.label}, ${y}`)}</div>`).join('')}</div>`
  }
  return legend([[years[years.length - 1], 'var(--one)'], ...years.slice(0, -1).map((y, i) => [y, 'var(--ink)', shape(i)])]) + `<div class="rows">${head}${fig.rows.map(row).join('')}${axisRow(0, c.max, c.unit, cols)}</div>`
}

function kTaskTable(fig, o) {
  const c = fig.chart
  const key = fig.series[0].key
  return (
    fig.groups
      .map((g) => {
        const rows = fig.rows.filter((r) => r.category === g.label)
        return `<section class="task-group"><h4 class="panel">${esc(g.label)} <span class="grp-val">${val(g.values[key], c.unit, `${g.label}: ${fig.series[0].label}`)}</span></h4>${rows
          .map(
            (r) => `<div class="task"><div class="task-h"><strong>${esc(r.label)}</strong>${val(r.values[key], c.unit, r.label)}</div><span class="mbar wide" data-tip="${tip(valText(r.values[key], c.unit), r.label, srcNote(r.values[key]))}"><i style="width:${pct((r.values[key].v / c.max) * 100)}"></i></span><p>${esc(r.description)}</p>${r.example ? `<blockquote>${esc(r.example)}</blockquote>` : ''}</div>`
          )
          .join('')}</section>`
      })
      .join('')
  )
}

function kStats(fig) {
  const c = fig.chart
  const tiles = fig.rows.map((r) => `<div class="stat"><span class="stat-l">${esc(r.label)}</span><span class="stat-v">${val(r.values[fig.series[0].key], c.unit, r.label)}</span></div>`)
  const more = (fig.stats || []).map((s) => `<div class="stat"><span class="stat-l">${esc(s.label)}</span><span class="stat-v">${val(s.value, s.unit, s.label)}</span></div>`)
  return `<div class="stats">${tiles.join('')}${more.join('')}</div>`
}

function kTable(fig, o) {
  const C = fig.columns
  const cols = C.map((c) => (typeof c === 'string' ? { key: null, label: c } : c))
  const head = `<tr>${cols.map((c) => `<th scope="col">${esc(c.label)}</th>`).join('')}</tr>`
  const cell = (r, c, i) => {
    if (r.cells) return esc(r.cells[i])
    if (c.key === 'label') return rowLabel(r, o)
    if (c.key === 'cluster' && r.cluster_entity && D.ent.has(r.cluster_entity)) return `<a href="#${entHash(r.cluster_entity)}">${esc(r.cluster)}</a>`
    return esc(r[c.key] ?? '')
  }
  const body = fig.rows.map((r) => `<tr class="${isHl(r, o) || (o.hl && r.cluster_entity === o.hl) ? 'hl' : ''}">${cols.map((c, i) => (i === 0 ? `<th scope="row">${cell(r, c, i)}</th>` : `<td>${cell(r, c, i)}</td>`)).join('')}</tr>`).join('')
  return `<div class="scroll"><table class="tbl stack"><thead>${head}</thead><tbody>${body}</tbody></table></div>`
}

// ---------- dispatch ----------
const KINDS = {
  bar: kBar,
  'bar-panels': kBar,
  'glyph-grid': kBar,
  diverging: kDiverging,
  'diverging-panels': (f, o) => kDiverging(f, o, unpanel(f)),
  column: kMulti,
  'grouped-columns': kMulti,
  'combo-columns': kMulti,
  'stacked-columns': kStacked,
  'stacked-bar': kStacked,
  'square-grid': kStacked,
  'stacked-panels': (f, o) => kStacked(f, o, unpanel(f)),
  waffle: kWaffle,
  heatmap: kHeatmap,
  radar: kRadar,
  scatter: kScatter,
  strip: kDots,
  'dot-range': kDots,
  dumbbell: kDots,
  'dot-groups': kDots,
  line: kLine,
  'line-panels': kLinePanels,
  'trend-panels': kTrendPanels,
  'small-multiple-bars': kSmallMultipleBars,
  'bar-with-dot-matrix': kDotMatrix,
  'bar-with-history': kHistory,
  'task-table': kTaskTable,
  stats: kStats,
  table: kTable,
}

export function renderChart(fig, o = {}) {
  const fn = KINDS[fig.chart.kind]
  if (!fn) return `<p class="site-note">No renderer for chart type ${esc(fig.chart.kind)}.</p>`
  try {
    return `<div class="chart k-${esc(fig.chart.kind)}">${fn(fig, o)}</div>`
  } catch (e) {
    console.error(fig.id, e)
    return `<p class="site-note">This figure could not be drawn (${esc(e.message)}). Its values are in the table view.</p>`
  }
}

// ---------- table view: every value in the figure with its provenance ----------
export function tableView(fig) {
  const k = fig.chart.kind
  if (k === 'table') return ''
  const unit = fig.chart.unit
  if (k === 'line-panels' || (k === 'line' && fig.rows[0].points)) return pointsTable(fig)
  const colsMap = new Map()
  const rows = []
  const add = (cells, key, label, rec) => {
    if (!colsMap.has(key)) colsMap.set(key, label)
    cells[key] = rec
  }
  const sLabel = (key) => seriesLabel(fig, key)
  for (const r of fig.rows) {
    const cells = {}
    if (r.values) for (const [key, rec] of Object.entries(r.values)) if (isVal(rec)) add(cells, key, sLabel(key), rec)
    if (r.panels) for (const [p, vals] of Object.entries(r.panels)) for (const [key, rec] of Object.entries(vals)) add(cells, `${p}|${key}`, `${p}: ${sLabel(key)}`, rec)
    if (r.history) for (const [y, rec] of Object.entries(r.history)) add(cells, `h${y}`, y, rec)
    if (r.points) for (const p of r.points) {
      add(cells, `p${p.x}`, p.x, p.y)
      if (p.ci_low) add(cells, `l${p.x}`, `${p.x}: interval low`, p.ci_low)
      if (p.ci_high) add(cells, `u${p.x}`, `${p.x}: interval high`, p.ci_high)
    }
    if (r.regions) for (const col of fig.columns) {
      const st = r.regions[col.key]
      add(cells, `g${col.key}`, col.label, st == null ? null : { text: st.above_global ? 'Exceeds global' : 'Not highlighted' })
    }
    if (r.origins) r.origins.forEach((x, i) => add(cells, `o${i}`, `Origin industry ${i + 1}`, { text: x.industry, rec: x.share }))
    rows.push({ r, cells })
  }
  if (fig.medians) for (const m of fig.medians) rows.push({ r: { label: `Median, ${m.group} (${m.panel})` }, cells: { med: m.value } }) && colsMap.set('med', 'Median')
  if (fig.series?.some((s) => s.global)) rows.unshift({ r: { label: 'Global' }, cells: Object.fromEntries(fig.series.map((s) => [s.key, s.global])) })
  if (fig.stats) for (const s of fig.stats) rows.push({ r: { label: s.label }, cells: { stat: { ...s.value, _unit: s.unit } } }) && colsMap.set('stat', 'Value')
  const keys = [...colsMap.keys()]
  const cellHTML = (x, label) => {
    if (x == null) return ''
    if (x.text) return esc(x.text) + (x.rec ? ' ' + val(x.rec, '%', label) : '')
    return val(x, x._unit || unit, label)
  }
  const head = `<tr><th scope="col">${esc(fig.rows[0]?.panel !== undefined ? 'Row' : '')}</th>${keys.map((k) => `<th scope="col">${esc(colsMap.get(k))}</th>`).join('')}</tr>`
  const body = rows.map(({ r, cells }) => `<tr><th scope="row">${esc(r.panel ? `${r.label} (${r.panel})` : r.label)}</th>${keys.map((k) => `<td>${cellHTML(cells[k], `${r.label}: ${colsMap.get(k)}`)}</td>`).join('')}</tr>`).join('')
  return `<div class="scroll"><table class="tv"><thead>${head}</thead><tbody>${body}</tbody></table></div>`
}

function pointsTable(fig) {
  const unit = fig.chart.unit
  const out = []
  for (const r of fig.rows) {
    if (r.points) out.push({ label: r.label, pts: r.points.map(([x, y]) => [typeof x === 'number' ? x.toFixed(2) : x, y]), end: r.end })
    if (r.series) for (const [k, pts] of Object.entries(r.series)) out.push({ label: `${r.label}: ${seriesLabel(fig, k)}`, pts, printed: r.printed_points?.[k] })
  }
  return `<p class="site-note">Traced line points (measured from the chart geometry, not printed in the report). Printed values are listed first.</p>${out
    .map(
      (l) => `<details class="pts"><summary>${esc(l.label)}${l.end ? ` · end value ${val(l.end, unit, l.label)}` : ''}${l.printed ? ' · ' + Object.entries(l.printed).map(([q, rec]) => `${esc(q)} ${val(rec, unit, l.label)}`).join(', ') : ''}</summary><p class="pts-list">${l.pts.map(([x, y]) => `${esc(x)}: <span class="v v-measured">${esc(num(+(+y).toFixed(2)))}</span>`).join(' · ')}</p></details>`
    )
    .join('')}`
}
