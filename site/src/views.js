// Page views. Each returns { title, html, after? }.
import { D, TYPES, chapters, chapterOfPassage, entHash, figuresOfChapter } from './data.js'
import { esc, isVal, num, plural, val, valText, SRC } from './fmt.js'
import { renderChart, tableView } from './charts.js'
import { KIND_LABEL, KIND_ORDER, queryHash, searchAll, snippet } from './search.js'
import { PROFILE_KIND, inProfiles, profileBlock, wireProfile } from './part2.js'
import { researchFor, themeHash, themesOfFigure } from './research.js'
import { wireBrowse } from './browsetable.js'

const typeOfRoute = { jobs: 'job', skills: 'skill', trends: 'trend', industries: 'industry', regions: 'region' }
const chapterLabel = (ch) => (ch === 'annex' ? 'Annex' : `Chapter ${ch}`)
const chapterHash = (ch) => (ch === 'annex' ? 'annex' : `chapter-${ch}`)
const figLink = (f) => `<a href="#${f.id}">${esc(f.ref)}</a>`

function cell(fig, rowIdx, key) {
  return fig?.rows?.[rowIdx]?.values?.[key]
}
function refVal(e, figId, key) {
  const ref = (e.refs || []).find((r) => r.fig === figId && r.row !== undefined)
  if (!ref) return null
  return cell(D.fig.get(figId), ref.row, key)
}

// Columns shown in the browse tables: figure values per entity, as printed or measured.
const KEY_COLS = {
  job: [
    { fig: 'fig-2-2', key: 'net', label: 'Net growth, 2027–2032' },
    { fig: 'fig-2-2', key: 'creation', label: 'Created' },
    { fig: 'fig-2-2', key: 'displacement', label: 'Displaced' },
  ],
  skill: [
    { fig: 'fig-3-3', key: 'share', label: 'Core skill in 2027' },
    { fig: 'fig-3-6', key: 'net', label: 'Net increasing use' },
    { fig: 'fig-3-10', key: 'share', label: 'Hard to hire' },
  ],
  trend: [
    { fig: 'fig-1-1', key: 'share', label: 'Expected to transform business' },
    { fig: 'fig-1-2', key: 'net', label: 'Net impact' },
  ],
  industry: [{ fig: 'fig-3-14', key: 'share', label: 'Training completion' }],
  region: [],
}
// Part II headline values for the types that have profiles
const P2_COLS = [
  { p2: 'churn', rank: 'churn', text: 'churn_title' },
  { p2: 'disruption', rank: 'disruption', text: 'disruption_title' },
  { p2: 'workforce_growth', rank: 'workforce-growth', text: 'wfsize_title' },
]
const GROUP_BY = { skill: 'category', trend: 'family', industry: 'cluster_id' }

// ---------- home ----------
export function home() {
  const counts = ['job', 'skill', 'trend', 'industry', 'region', 'economy'].map((t) => `${(D.byType[t] || []).length} ${TYPES[t].many.toLowerCase()}`)
  const top = (t) => [...(D.byType[t] || [])].sort((a, b) => b.refs.length - a.refs.length)[0]
  const chips = ['skill', 'job', 'trend', 'industry'].map(top).filter(Boolean)
  const f24 = D.fig.get('fig-2-4')
  const f21 = D.fig.get('fig-2-1')
  const stat = (r) => `<div class="stat"><span class="stat-v">${val(r.values.m, 'M', r.label)}</span><span class="stat-l">${esc(r.label)}</span></div>`
  const stats = f24 ? `${f24.rows.map(stat).join('')}${(f24.stats || []).slice(0, 1).map((s) => `<div class="stat"><span class="stat-v">${val(s.value, s.unit, s.label)}</span><span class="stat-l">${esc(s.label)}</span></div>`).join('')}` : ''
  const mini = (panel, n) => {
    const rows = f21.rows.filter((r) => r.panel === panel).slice(0, n)
    const max = Math.max(...f21.rows.map((r) => Math.abs(r.values.net.v)))
    return `<div class="mini-bars"><h3>${esc(panel)}</h3>${rows
      .map((r) => `<a class="mb" href="#${entHash(r.entity)}"><span class="mb-l">${esc(r.label)}</span><span class="mb-t"><i style="width:${((Math.abs(r.values.net.v) / max) * 100).toFixed(2)}%;background:${r.values.net.v < 0 ? 'var(--neg)' : 'var(--pos)'}"></i></span>${val(r.values.net, '%', r.label)}</a>`)
      .join('')}</div>`
  }
  const panels = f21 ? [...new Set(f21.rows.map((r) => r.panel))] : []
  const chs = chapters().filter((c) => c.num)
  const browse = ['job', 'skill', 'trend', 'industry', 'region', 'economy']
    .map((t) => {
      const list = [...(D.byType[t] || [])].sort((a, b) => b.refs.length + b.mentions.length - (a.refs.length + a.mentions.length) || a.name.localeCompare(b.name)).slice(0, 6)
      return `<div class="idx-col"><h3><a href="#${TYPES[t].route}">${esc(TYPES[t].many)}</a> <span class="count">${(D.byType[t] || []).length}</span></h3><ul>${list.map((e) => `<li><a href="#${entHash(e.id)}">${esc(e.name)}</a></li>`).join('')}</ul><a class="more" href="#${TYPES[t].route}">All ${esc(TYPES[t].many.toLowerCase())}</a></div>`
    })
    .join('')
  const kf = D.passages.filter((p) => p.chapter === 'Key findings' && p.kind === 'body').slice(0, 3)
  return {
    title: '',
    html: `
<section class="hero band-x">
  <div class="hero-main">
    <h1>Search the Future of Jobs Report&nbsp;2027</h1>
    <p class="lede">${esc(counts.slice(0, -1).join(', '))} and ${esc(counts.at(-1))}, each linked to every figure and passage about it in the World Economic Forum report.</p>
    <form class="qbox big" id="homesearch" role="search" autocomplete="off">
      <label for="q-home" class="vh">Search the report</label>
      <input id="q-home" type="search" placeholder="Try a job, a skill or a phrase" spellcheck="false" aria-autocomplete="list" aria-controls="dd-home" aria-expanded="false">
      <button type="submit">Search</button>
      <div class="dd" id="dd-home" role="listbox" hidden></div>
    </form>
    <p class="chips">Try ${chips.map((e) => `<a href="#${entHash(e.id)}">${esc(e.short_src === 'wef' && e.short ? e.short : e.name)}</a>`).join('')}</p>
  </div>
  <div class="hero-fig">
    <p class="fig-k">${f24 ? `${figLink(f24)} · ${esc(f24.title)}` : ''}</p>
    <div class="stats hero-stats">${stats}</div>
    ${f21 ? `<p class="fig-k">${figLink(f21)} · ${esc(f21.title)}</p><div class="mini-pair">${panels.map((p) => mini(p, 5)).join('')}</div>` : ''}
  </div>
</section>
<section class="band-x idx">
  <h2>Browse the atlas</h2>
  <div class="idx-grid">${browse}</div>
</section>
<section class="band-x tint">
  <div class="two">
    <div>
      <h2>Read the report</h2>
      <ol class="chap-list">${chs.map((c) => `<li><a href="#${c.key}"><span class="cn">${esc(c.num)}</span><span class="ct">${esc(c.title)}</span><span class="cf">${plural(figuresOfChapter(c).length, 'figure')}</span></a></li>`).join('')}</ol>
      <p><a href="#chapters">All sections, including the introduction, conclusion and methodology</a></p>
    </div>
    <div>
      <h2>Key findings <span class="pg">p.6</span></h2>
      ${kf.map((p) => `<p class="quote">${esc(p.text)} <a class="pg" href="#${p.id}">p.${p.page}</a></p>`).join('')}
      <p><a href="#key-findings">All key findings</a></p>
    </div>
  </div>
</section>`,
  }
}

// ---------- browse ----------
export function browse(route) {
  const type = typeOfRoute[route]
  const ents = [...(D.byType[type] || [])].sort((a, b) => a.name.localeCompare(b.name))
  const p2 = ['region', 'industry'].includes(type) ? P2_COLS.map((c) => ({ ...c, label: D.P.text[c.text] })) : []
  const cols = [...(KEY_COLS[type] || []), ...p2]
  const colVal = (e, c) => (c.p2 ? D.prof.get(e.id)?.[c.p2]?.value : refVal(e, c.fig, c.key))
  const colUnit = (c) => (c.p2 ? '%' : D.fig.get(c.fig).chart.unit)
  const gKey = GROUP_BY[type]
  const groupName = (e) => (gKey === 'cluster_id' ? D.ent.get(e.cluster_id)?.name : e[gKey]) || ''
  const head = `<tr><th scope="col" data-sort="name" aria-sort="ascending"><button type="button">${esc(TYPES[type].one)}</button></th>${gKey ? `<th scope="col" data-sort="group"><button type="button">${gKey === 'cluster_id' ? 'Cluster' : gKey === 'family' ? 'Family' : 'Category'}</button></th>` : ''}${cols
    .map((c, i) => `<th scope="col" class="n" data-sort="c${i}"><button type="button">${esc(c.label)}</button>${c.p2 ? `<a class="fref" href="#rank--${c.rank}--${type}">Profiles</a>` : `<a class="fref" href="#${c.fig}">${esc(D.fig.get(c.fig)?.ref.replace('Figure ', 'Fig. ') || '')}</a>`}</th>`)
    .join('')}<th scope="col" class="n" data-sort="refs"><button type="button">Figures</button></th><th scope="col" class="n" data-sort="ment"><button type="button">Passages</button></th></tr>`
  const rows = ents
    .map((e) => {
      const vals = cols.map((c) => colVal(e, c))
      return `<tr data-name="${esc(e.name.toLowerCase())}" data-group="${esc(groupName(e))}" ${vals.map((x, i) => `data-c${i}="${isVal(x) && typeof x.v === 'number' ? x.v : ''}"`).join(' ')} data-refs="${e.refs.length}" data-ment="${e.mentions.length}">
        <th scope="row"><a href="#${entHash(e.id)}">${esc(e.name)}</a>${e.only_in ? ' <span class="tag">one figure only</span>' : ''}</th>
        ${gKey ? `<td>${esc(groupName(e))}</td>` : ''}
        ${vals.map((x, i) => `<td class="n">${x ? val(x, colUnit(cols[i]), `${e.name}: ${cols[i].label}`) : ''}</td>`).join('')}
        <td class="n">${e.refs.length}</td><td class="n">${e.mentions.length}</td></tr>`
    })
    .join('')
  const extraTypes = { trend: 'family', skill: 'category', industry: 'cluster' }[type]
  const extra = extraTypes
    ? `<p class="also">${esc(TYPES[extraTypes].many)}: ${(D.byType[extraTypes] || []).map((e) => `<a href="#${entHash(e.id)}">${esc(e.name)}</a>`).join(' · ')}</p>`
    : ''
  return {
    title: TYPES[type].many,
    html: `<section class="band-x page-head"><h1>${esc(TYPES[type].many)}</h1>
      <p class="lede">${plural(ents.length, TYPES[type].one.toLowerCase())} named in the figures of Part I${p2.length ? ', each with a two-page profile in Part II' : ''}. Select a column heading to sort; select a name for its profile.</p>${extra}
      <div class="rowfilter"><label>Filter <input type="search" id="bfilter" placeholder="Type part of a name" spellcheck="false"></label></div></section>
      <section class="band-x"><div class="scroll"><table class="browse" id="btable"><thead>${head}</thead><tbody>${rows}</tbody></table></div>
      <p class="site-note">Values are shown exactly as in the figure named in each column heading${p2.length ? ', or as printed in each Part II profile (columns marked “Profiles”)' : ''}. Italic values are measured from the chart, not printed. Empty cells mean the figure does not include that ${esc(TYPES[type].one.toLowerCase())}.</p></section>`,
    after: (root) => wireBrowse(root),
  }
}

// ---------- profile ----------
function windowRows(fig, ref) {
  const rows = fig.rows
  const i = ref.row
  const n = 4
  const panel = rows[i].panel
  const same = rows.map((r, j) => [r, j]).filter(([r]) => r.panel === panel)
  const pos = same.findIndex(([, j]) => j === i)
  const a = Math.max(0, pos - n)
  const b = Math.min(same.length, pos + n + 1)
  return { rows: same.slice(a, b).map(([r]) => r), a: a + 1, b, total: same.length }
}

function focus(fig, ref, e) {
  const k = fig.chart.kind
  const o = { hl: e.id }
  if (ref.col !== undefined || ref.column !== undefined) {
    const colKey = ref.col ?? ref.column
    if (k === 'heatmap') {
      const rows = fig.rows
        .filter((r) => isVal(r.values[colKey]))
        .map((r) => ({ label: r.label, entity: r.entity, values: { x: r.values[colKey] } }))
        .sort((a, b) => b.values.x.v - a.values.x.v)
      const c = fig.chart
      return { note: `${plural(rows.length, 'row')} of the heatmap for ${e.name}, sorted from highest to lowest.`, html: renderChart({ ...fig, chart: { kind: 'bar', unit: c.unit, min: Math.min(0, c.min), max: c.max }, series: [{ key: 'x', label: e.name }], rows, groups: null }, {}) }
    }
    if (k === 'bar-with-dot-matrix') {
      const col = fig.columns.find((c) => c.key === colKey)
      const above = fig.rows.filter((r) => r.regions?.[col.key]?.above_global)
      const below = fig.rows.filter((r) => r.regions?.[col.key] && !r.regions[col.key].above_global)
      return { html: `<div class="two tight"><div><h4 class="panel">Highlighted: exceeds the global share</h4><ul class="plain">${above.map((r) => `<li>${esc(r.label)} <span class="muted">(global ${esc(valText(r.values.global, '%'))})</span></li>`).join('')}</ul></div><div><h4 class="panel">Not highlighted</h4><ul class="plain">${below.map((r) => `<li>${esc(r.label)} <span class="muted">(global ${esc(valText(r.values.global, '%'))})</span></li>`).join('')}</ul></div></div>` }
    }
    return { html: renderChart(fig, o) }
  }
  const row = fig.rows[ref.row]
  if (!row) return { html: '' }
  if (k === 'heatmap') {
    const rows = fig.columns
      .filter((c) => isVal(row.values[c.key]))
      .map((c) => ({ label: c.label, entity: c.entity, values: { x: row.values[c.key] } }))
      .sort((a, b) => b.values.x.v - a.values.x.v)
    const c = fig.chart
    return { note: `${e.name} across ${plural(rows.length, 'column')} of the heatmap, sorted from highest to lowest.`, html: renderChart({ ...fig, chart: { kind: 'bar', unit: c.unit, min: Math.min(0, c.min), max: c.max }, series: [{ key: 'x', label: e.name }], rows, groups: null }, {}) }
  }
  if (k === 'radar') {
    const all = fig.rows.flatMap((r) => Object.values(r.values).map((x) => x.v))
    const rows = fig.chart.axes.map((a) => ({ label: a.category || a.label, entity: D.ents.find((x) => x.type === 'category' && x.name === a.category)?.id, values: { x: row.values[a.key] } }))
    return { html: renderChart({ ...fig, chart: { kind: 'bar', unit: 'pp', min: Math.min(0, ...all), max: Math.max(...all) }, series: [{ key: 'x', label: e.name }], rows, groups: null }, {}) }
  }
  if (['scatter', 'line', 'trend-panels'].includes(k)) return { html: renderChart(fig, o) }
  if (['line-panels', 'small-multiple-bars'].includes(k)) return { html: renderChart({ ...fig, rows: [row] }, o) }
  if (k === 'table') {
    const rows = fig.rows.filter((r) => r === row || (row.cluster && r.cluster === row.cluster))
    return { html: renderChart({ ...fig, rows }, o) }
  }
  if (fig.rows.length <= 16) return { html: renderChart(fig, o) }
  const w = windowRows(fig, ref)
  return {
    note: `Rows ${w.a}–${w.b} of ${w.total}${row.panel ? ` in “${row.panel}”` : ''}, in the order the report shows them.`,
    html: renderChart({ ...fig, rows: w.rows }, o),
  }
}

function extremes(pairs, unit) {
  const ok = pairs.filter(([, x]) => isVal(x) && typeof x.v === 'number').sort((a, b) => b[1].v - a[1].v)
  if (!ok.length) return ''
  const [hi, lo] = [ok[0], ok[ok.length - 1]]
  return `<span class="kv"><span class="k">Highest</span> ${esc(hi[0])} ${val(hi[1], unit, hi[0])}</span><span class="kv"><span class="k">Lowest</span> ${esc(lo[0])} ${val(lo[1], unit, lo[0])}</span><span class="kv"><span class="k">of</span> ${ok.length}</span>`
}

function rowSummary(fig, ref) {
  const unit0 = fig.chart.unit
  if (ref.col !== undefined && fig.chart.kind === 'heatmap') return extremes(fig.rows.map((r) => [r.label, r.values[ref.col]]), unit0)
  if (ref.col !== undefined && fig.chart.kind === 'bar-with-dot-matrix') {
    const n = fig.rows.filter((r) => r.regions?.[ref.col]?.above_global).length
    return `<span class="kv"><span class="k">Exceeds the global share for</span> ${n} of ${fig.rows.length} talent pools</span>`
  }
  if (ref.row === undefined) return ''
  const r0 = fig.rows[ref.row]
  if (r0 && fig.chart.kind === 'heatmap') return extremes(fig.columns.map((c) => [c.label, r0.values[c.key]]), unit0)
  if (r0?.printed_points) return Object.entries(r0.printed_points).flatMap(([k, pts]) => Object.entries(pts).map(([q, x]) => `<span class="kv"><span class="k">${esc((fig.series || []).find((s) => s.key === k)?.label || k)}, ${esc(q)}</span> ${val(x, unit0, r0.label)}</span>`)).join('')
  const r = fig.rows[ref.row]
  if (!r) return ''
  const unit = fig.chart.unit
  const parts = []
  const lab = (key) => (fig.series || []).find((s) => s.key === key)?.label || fig.chart.axes?.find((a) => a.key === key)?.label || fig.columns?.find((c) => c.key === key)?.label || key
  if (r.values && fig.chart.kind !== 'heatmap') for (const [k, x] of Object.entries(r.values)) if (isVal(x)) parts.push(`<span class="kv"><span class="k">${esc(lab(k))}</span> ${val(x, unit === 'rank' ? '' : unit, `${r.label}: ${lab(k)}`)}</span>`)
  if (r.panels) for (const [p, vals] of Object.entries(r.panels)) for (const [k, x] of Object.entries(vals)) parts.push(`<span class="kv"><span class="k">${esc(p)}: ${esc(lab(k))}</span> ${val(x, unit, r.label)}</span>`)
  if (r.panel) parts.unshift(`<span class="kv"><span class="k">Panel</span> ${esc(r.panel)}</span>`)
  return parts.slice(0, 8).join('')
}

const mentionTerms = (e) => [e.name, e.full_name, ...(e.labels || []), e.short_src === 'wef' ? e.short : null].filter(Boolean).map((t) => t.toLowerCase())

export function profile(e) {
  const T = TYPES[e.type]
  const parent = e.category_id || e.family_id || e.cluster_id
  const parentEnt = parent && D.ent.get(parent)
  const members = e.members ? e.members.map((id) => D.ent.get(id)).filter(Boolean) : D.ents.filter((x) => x.category_id === e.id || x.family_id === e.id || x.cluster_id === e.id)
  const siblings = parentEnt ? D.ents.filter((x) => x !== e && (x.category_id === parent || x.family_id === parent || x.cluster_id === parent)) : []
  const refs = (e.refs || []).filter((r) => D.fig.has(r.fig))
  const uniqFigs = [...new Set(refs.map((r) => r.fig))]
  const summary = refs
    .map((r) => {
      const f = D.fig.get(r.fig)
      return `<tr><th scope="row"><a href="#${f.id}">${esc(f.ref)}</a>${f.partner ? `<span class="tag partner">${esc(f.partner)}</span>` : ''}</th><td>${esc(f.title)}${r.combination ? ` <span class="muted">(${esc(r.combination)})</span>` : ''}${r.taxonomy ? ` <span class="muted">(${esc(r.taxonomy)} industry taxonomy)</span>` : ''}</td><td class="kvs">${rowSummary(f, r)}</td></tr>`
    })
    .join('')
  const panels = refs
    .filter((r, i) => refs.findIndex((x) => x.fig === r.fig) === i)
    .map((r) => {
      const f = D.fig.get(r.fig)
      const { html, note } = focus(f, r, e)
      return `<article class="ctx" id="ctx-${f.id}"><header><h3><a href="#${f.id}">${esc(f.ref)}</a> ${esc(f.title)}</h3><p class="ctx-m">p.${f.page}${f.partner ? ` · Partner data: ${esc(f.partner)}${f.box ? ` (${esc(f.box)})` : ''}` : ''}</p>${f.subtitle ? `<p class="sub">${esc(f.subtitle)}</p>` : ''}</header>${note ? `<p class="site-note">${esc(note)}</p>` : ''}${html}</article>`
    })
    .join('')
  const terms = mentionTerms(e)
  const ment = e.mentions.map((id) => D.pas.get(id)).filter(Boolean)
  const mentHTML = ment
    .map((p, i) => {
      const ch = chapterOfPassage(p)
      return `<li class="${i >= 8 ? 'more-item' : ''}" ${i >= 8 ? 'hidden' : ''}><p>${snippet(p.text, terms, 320)}</p><p class="pmeta"><a href="#${p.id}">p.${p.page}${ch ? ` · ${esc(ch.num ? 'Chapter ' + ch.num : ch.title)}` : ''}</a>${p.kind === 'box' ? ' · in a box' : ''}</p></li>`
    })
    .join('')
  const labels = (e.labels || []).filter((l) => l !== e.name)
  const prof = D.prof.get(e.id)
  return {
    title: e.name,
    html: `
<section class="band-x page-head prof-head">
  <p class="kicker"><a href="#${T.route}">${esc(T.one)}</a>${parentEnt ? ` · <a href="#${entHash(parentEnt.id)}">${esc(parentEnt.name)}</a>` : ''}</p>
  <h1>${esc(e.name)}</h1>
  ${e.full_name && e.full_name !== e.name ? `<p class="lede">Full name in the report: ${esc(e.full_name)}</p>` : ''}
  ${labels.length ? `<p class="lede">Also labelled in the report as: ${labels.map((l) => `“${esc(l)}”`).join(', ')}</p>` : ''}
  <p class="facts">${prof ? `<span><a href="#profile">${esc(PROFILE_KIND[prof.type])}</a>, pp.${prof.pages[0]}–${prof.pages[1]}</span>` : ''}${uniqFigs.length ? `<span><strong>${uniqFigs.length}</strong> ${uniqFigs.length === 1 ? 'figure' : 'figures'}</span>` : ''}<span><strong>${ment.length}</strong> report ${ment.length === 1 ? 'passage' : 'passages'}</span>${members.length ? `<span><strong>${members.length}</strong> ${esc((members[0] ? TYPES[members[0].type].many : '').toLowerCase())}</span>` : ''}</p>
  ${e.only_in === 'part2' ? `<p class="site-note">This role appears only in the Part II profiles, not in the figures of Part I.</p>` : e.only_in ? `<p class="site-note">This role appears only in ${esc(e.only_in)}. It is kept separate from similarly named roles elsewhere in the report because the labels differ.</p>` : ''}
</section>
${prof ? profileBlock(prof) : ''}
${inProfiles(e)}
${members.length ? `<section class="band-x"><h2>${esc(TYPES[members[0].type].many)} in this ${esc(T.one.toLowerCase())}</h2><ul class="cols">${members.map((m) => `<li><a href="#${entHash(m.id)}">${esc(m.name)}</a> <span class="muted">${m.refs.length} fig.</span></li>`).join('')}</ul></section>` : ''}
${refs.length ? `<section class="band-x"><h2>Values in ${prof ? 'the figures of Part I' : 'the report'}</h2><div class="scroll"><table class="summary stack"><thead><tr><th scope="col">Figure</th><th scope="col">Title</th><th scope="col">Values</th></tr></thead><tbody>${summary}</tbody></table></div></section>` : ''}
${panels ? `<section class="band-x"><h2>In context</h2><div class="ctx-list">${panels}</div></section>` : ''}
<section class="band-x tint"><h2>In the report text</h2>${ment.length ? `<ol class="mentions">${mentHTML}</ol>${ment.length > 8 ? `<button type="button" class="btn" id="morement">Show all ${ment.length} passages</button>` : ''}` : `<p>No passage of the report text names ${esc(e.name)} in these words.</p>`}
<p class="site-note">Passages are matched on the name${labels.length || e.full_name ? ' and the other labels the report uses' : ''}, as whole words. Report text is quoted verbatim.</p></section>
${researchFor(e)}
${siblings.length ? `<section class="band-x"><h2>Other ${esc(T.many.toLowerCase())} in ${esc(parentEnt.name)}</h2><ul class="cols">${siblings.map((m) => `<li><a href="#${entHash(m.id)}">${esc(m.name)}</a></li>`).join('')}</ul></section>` : ''}`,
    after: (root) => {
      wireProfile(root)
      root.querySelector('#morement')?.addEventListener('click', (ev) => {
        for (const li of root.querySelectorAll('.mentions .more-item')) li.hidden = false
        ev.target.remove()
      })
    },
  }
}

// ---------- figure ----------
function provenance(fig) {
  const c = { printed: 0, measured: 0, colour: 0 }
  const walk = (x) => {
    if (Array.isArray(x)) return x.forEach(walk)
    if (x && typeof x === 'object') {
      if (isVal(x)) return void (c[x.src] = (c[x.src] || 0) + 1)
      Object.values(x).forEach(walk)
    }
  }
  walk(fig.rows)
  walk(fig.series)
  walk(fig.stats)
  walk(fig.medians)
  walk(fig.groups)
  walk(fig.extra)
  const parts = Object.entries(c)
    .filter(([, n]) => n)
    .map(([k, n]) => `<span class="pv">${n.toLocaleString('en-GB')} ${k === 'printed' ? 'printed in the report' : k === 'measured' ? 'measured from the chart, set as <span class="v v-measured">12.3</span>' : 'read from cell colour, set as <span class="v v-colour">12.3</span>'}</span>`)
  return parts.length ? `<p class="prov"><span class="lab">Values</span>${parts.join('')}</p>` : ''
}

export function figureFrame(fig, o = {}) {
  const h = o.level || 2
  return `<figure class="figure" id="f-${fig.id}">
    <figcaption>
      <p class="fig-k"><a href="#${fig.id}">${esc(fig.ref)}</a>${fig.box ? ` · ${esc(fig.box)}` : ''} · p.${fig.page}${fig.partner ? ` · <span class="tag partner">Partner data: ${esc(fig.partner)}</span>` : ''}</p>
      <h${h} class="fig-t">${esc(fig.title)}</h${h}>
      ${fig.subtitle ? `<p class="sub">${esc(fig.subtitle)}</p>` : ''}
    </figcaption>
    ${provenance(fig)}
    ${renderChart(fig, o)}
    ${o.compact ? '' : `<details class="tview"><summary>Table view: every value with its source</summary>${tableView(fig) || '<p class="site-note">This figure is a table; it is shown in full above.</p>'}</details>`}
    <div class="fig-foot">${fig.source ? `<p><span class="lab">Source</span> ${esc(fig.source)}</p>` : ''}${fig.note ? `<p><span class="lab">Note</span> ${esc(fig.note)}</p>` : ''}</div>
    ${[fig.method_note, fig.note_points, fig.note_average].filter(Boolean).map((n) => `<p class="site-note">${esc(n)}</p>`).join('')}
  </figure>`
}

export function figurePage(fig, hl) {
  const i = D.figs.indexOf(fig)
  const prev = D.figs[i - 1]
  const next = D.figs[i + 1]
  const refText = fig.ref.replace(/^(Figure|Table)\s+/, '')
  const word = fig.ref.split(' ')[0]
  const re = new RegExp(`\\b${word}s?\\s+${refText.replace('.', '\\.')}(?![\\d.])`, 'i')
  const cites = D.passages.filter((p) => p.kind !== 'heading' && re.test(p.text))
  const ents = [...new Set(fig.rows.flatMap((r) => [r.entity, r.cluster_entity, ...(r.entities || [])]).concat((fig.columns || []).map((c) => c.entity)).filter((id) => id && D.ent.has(id)))]
  return {
    title: `${fig.ref}: ${fig.title}`,
    html: `<section class="band-x crumbs"><a href="#${chapterHash(fig.chapter)}">${esc(chapterLabel(fig.chapter))}</a>${fig.section ? ` · section ${esc(fig.section)}` : ''}</section>
<section class="band-x fig-page">${figureFrame(fig, { hl, level: 1 })}</section>
${cites.length ? `<section class="band-x tint"><h2>Where the report discusses ${esc(fig.ref)}</h2><ol class="mentions">${cites.map((p) => `<li><p>${snippet(p.text, [`${word} ${refText}`, `${word}s ${refText}`], 360)}</p><p class="pmeta"><a href="#${p.id}">p.${p.page}</a></p></li>`).join('')}</ol></section>` : ''}
${ents.length ? `<section class="band-x"><h2>Profiles in this figure</h2><ul class="cols">${ents.map((id) => `<li><a href="#${entHash(id)}">${esc(D.ent.get(id).name)}</a></li>`).join('')}</ul></section>` : ''}
${themesOfFigure(fig).length ? `<section class="band-x"><h2>Career theory and research</h2><p>Research themes that cite this figure: ${themesOfFigure(fig).map((t) => `<a href="#${themeHash(t.id)}">${esc(t.title)}</a>`).join(', ')}.</p><p class="site-note">The research themes are site editorial, not WEF text.</p></section>` : ''}
<nav class="band-x prevnext" aria-label="Figures">${prev ? `<a href="#${prev.id}">← ${esc(prev.ref)}</a>` : '<span></span>'}${next ? `<a href="#${next.id}">${esc(next.ref)} →</a>` : ''}</nav>`,
  }
}

// ---------- report reader ----------
export function chaptersIndex() {
  const list = chapters()
  return {
    title: 'Report',
    html: `<section class="band-x page-head"><h1>The report, section by section</h1><p class="lede">Part I of the Future of Jobs Report 2027, quoted verbatim with page numbers and its figures redrawn. Part II, the economy, region, industry and industry-cluster profiles (pp.119–339), is under <a href="#economies">Economies</a> and on each region, industry and cluster page.</p></section>
<section class="band-x"><ol class="chap-list wide">${list
      .map((c) => {
        const figs = figuresOfChapter(c)
        const n = D.passages.filter((p) => p.chapter === c.title || String(p.chapter) === String(c.num)).length
        const secs = D.toc.filter((t) => t.level === 2 && c.num && String(t.num).startsWith(c.num + '.'))
        return `<li><a href="#${c.key}"><span class="cn">${esc(c.num || '')}</span><span class="ct">${esc(c.title)}</span><span class="cf">p.${c.page} · ${plural(n, 'passage')}${figs.length ? ` · ${plural(figs.length, 'figure')}` : ''}</span></a>${secs.length ? `<ul>${secs.map((s) => `<li>${esc(s.num)} ${esc(s.title)} <span class="muted">p.${s.page}</span></li>`).join('')}</ul>` : ''}</li>`
      })
      .join('')}</ol></section>`,
  }
}

function linkEntities(p, idx) {
  const list = idx.get(p.id)
  if (!list) return esc(p.text)
  const text = p.text
  const hits = []
  for (const [term, id] of list) {
    const re = new RegExp(`(?<![\\p{L}\\p{N}])${term.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\p{L}\\p{N}])`, 'iu')
    const m = re.exec(text)
    if (m && !hits.some((h) => m.index < h.b && m.index + m[0].length > h.a)) hits.push({ a: m.index, b: m.index + m[0].length, id })
  }
  hits.sort((x, y) => x.a - y.a)
  let out = ''
  let last = 0
  for (const h of hits) {
    out += esc(text.slice(last, h.a)) + `<a class="ent" href="#${entHash(h.id)}">${esc(text.slice(h.a, h.b))}</a>`
    last = h.b
  }
  return out + esc(text.slice(last))
}

let mentionIndex
function getMentionIndex() {
  if (mentionIndex) return mentionIndex
  mentionIndex = new Map()
  for (const e of D.ents) {
    const terms = [e.name, e.full_name, ...(e.labels || [])].filter(Boolean).sort((a, b) => b.length - a.length)
    for (const id of e.mentions) {
      const l = mentionIndex.get(id) || []
      for (const t of terms) l.push([t, e.id])
      mentionIndex.set(id, l)
    }
  }
  for (const l of mentionIndex.values()) l.sort((a, b) => b[0].length - a[0].length)
  return mentionIndex
}

export function reader(c, focusId) {
  const list = chapters()
  const i = list.indexOf(c)
  const ps = D.passages.filter((p) => p.chapter === c.title || (c.num && String(p.chapter) === String(c.num)))
  const figs = figuresOfChapter(c)
  const idx = getMentionIndex()
  // Place each figure after the first passage that cites it, else after the last passage on its page.
  const after = new Map()
  for (const f of figs) {
    const refText = f.ref.replace(/^(Figure|Table)\s+/, '')
    const word = f.ref.split(' ')[0]
    const re = new RegExp(`\\b${word}\\s+${refText.replace('.', '\\.')}(?![\\d.])`, 'i')
    let at = ps.find((p) => p.kind !== 'heading' && re.test(p.text) && p.page >= f.page - 1)
    if (!at) at = [...ps].reverse().find((p) => p.page <= f.page)
    const key = at ? at.id : '_end'
    after.set(key, [...(after.get(key) || []), f])
  }
  let page = null
  let body = ''
  for (const p of ps) {
    const marker = p.page !== page ? `<span class="pmark" aria-label="Page ${p.page}">p.${p.page}</span>` : ''
    page = p.page
    if (p.kind === 'heading') {
      const lvl = Math.min(4, (p.level || 2) + 1)
      body += `<h${lvl} class="rh" id="${p.id}">${marker}${esc(p.text)}</h${lvl}>`
    } else if (p.kind === 'endnote') {
      body += `<p class="rp endnote" id="${p.id}">${marker}<span class="en">${esc(p.num ?? '')}</span> ${esc(p.text)}</p>`
    } else {
      body += `<p class="rp ${p.kind === 'box' ? 'box' : ''} ${p.id === focusId ? 'focus' : ''}" id="${p.id}">${marker}${linkEntities(p, idx)}</p>`
    }
    for (const f of after.get(p.id) || []) body += figureFrame(f, { level: 3 })
  }
  for (const f of after.get('_end') || []) body += figureFrame(f, { level: 3 })
  const secs = ps.filter((p) => p.kind === 'heading' && p.level >= 2)
  const prev = list[i - 1]
  const next = list[i + 1]
  return {
    title: c.title,
    html: `<section class="band-x page-head reader-head"><p class="kicker"><a href="#chapters">Report</a> · p.${c.page}${c.to_page ? `–${c.to_page}` : ''}</p><h1>${c.num ? `<span class="cnum">${esc(c.num)}</span> ` : ''}${esc(c.title)}</h1>
      ${figs.length ? `<p class="lede">${plural(ps.filter((p) => p.kind !== 'heading').length, 'passage')} and ${plural(figs.length, 'figure')}. Names of jobs, skills, trends, industries and regions link to their profiles.</p>` : ''}</section>
<div class="band-x reader">
  ${secs.length || figs.length ? `<nav class="toc" aria-label="In this chapter"><p class="toc-h">In this chapter</p><ul>${secs.map((s) => `<li class="l${s.level}"><button type="button" data-go="${s.id}">${esc(s.text)}</button></li>`).join('')}</ul>${figs.length ? `<p class="toc-h">Figures</p><ul class="figs">${figs.map((f) => `<li><button type="button" data-go="f-${f.id}">${esc(f.ref.replace('Figure ', 'Fig. '))} ${esc(f.title)}</button></li>`).join('')}</ul>` : ''}</nav>` : ''}
  <article class="text">${body}</article>
</div>
<nav class="band-x prevnext" aria-label="Chapters">${prev ? `<a href="#${prev.key}">← ${esc(prev.title)}</a>` : '<span></span>'}${next ? `<a href="#${next.key}">${esc(next.title)} →</a>` : ''}</nav>`,
    after: (root) => {
      root.querySelector('.toc')?.addEventListener('click', (e) => {
        const b = e.target.closest('[data-go]')
        if (b) document.getElementById(b.dataset.go)?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' })
      })
      if (focusId) requestAnimationFrame(() => document.getElementById(focusId)?.scrollIntoView({ block: 'center' }))
    },
  }
}

// ---------- search results ----------
export function searchPage(q) {
  const { items, passages } = searchAll(q)
  const groups = {}
  for (const h of items) (groups[h.kind] ||= []).push(h)
  const terms = [...new Set(passages.flatMap((r) => r.terms))]
  const kinds = KIND_ORDER.filter((k) => groups[k])
  const filters = `<div class="chips filters" role="group" aria-label="Show"><button type="button" class="on" data-k="all">All</button>${kinds.map((k) => `<button type="button" data-k="${k}">${esc(KIND_LABEL[k])} <span class="count">${groups[k].length}</span></button>`).join('')}${passages.length ? `<button type="button" data-k="text">Report text <span class="count">${passages.length}</span></button>` : ''}</div>`
  const sections = kinds
    .map((k) => `<section class="res" data-k="${k}"><h2>${esc(KIND_LABEL[k])}</h2><ul class="res-list">${groups[k].map((h) => `<li><a href="${esc(h.href)}">${esc(h.name)}</a><span class="muted">${esc(h.sub)}</span></li>`).join('')}</ul></section>`)
    .join('')
  const pass = passages.length
    ? `<section class="res" data-k="text"><h2>Report text</h2><ol class="mentions" id="plist">${passages
        .map((r, i) => `<li ${i >= 25 ? 'hidden class="more-item"' : ''}><p>${snippet(r.p.text, r.terms, 320)}</p><p class="pmeta"><a href="#${r.p.id}">p.${r.p.page} · ${esc(chapterOfPassage(r.p)?.num ? 'Chapter ' + chapterOfPassage(r.p).num : r.p.chapter)}</a></p></li>`)
        .join('')}</ol>${passages.length > 25 ? `<button type="button" class="btn" id="morepass">Show all ${passages.length}</button>` : ''}</section>`
    : ''
  const none = !items.length && !passages.length
  return {
    title: `Search: ${q}`,
    html: `<section class="band-x page-head"><h1>Results for “${esc(q)}”</h1>
<form class="qbox big" id="pagesearch" role="search" autocomplete="off"><label for="q-page" class="vh">Search</label><input id="q-page" type="search" value="${esc(q)}" spellcheck="false" aria-autocomplete="list" aria-controls="dd-page" aria-expanded="false"><button type="submit">Search</button><div class="dd" id="dd-page" role="listbox" hidden></div></form>
${none ? '' : filters}</section>
<div class="band-x results">${none ? `<p>Nothing in the report matches “${esc(q)}”. Search allows small typos; try fewer or shorter words.</p>` : sections + pass}</div>
${terms.length ? `<div class="band-x"><p class="site-note">Matched words: ${esc(terms.slice(0, 12).join(', '))}. Close spellings count as matches.</p></div>` : ''}`,
    after: (root) => {
      root.querySelector('.filters')?.addEventListener('click', (e) => {
        const b = e.target.closest('button')
        if (!b) return
        for (const x of root.querySelectorAll('.filters button')) x.classList.toggle('on', x === b)
        for (const s of root.querySelectorAll('.res')) s.hidden = b.dataset.k !== 'all' && s.dataset.k !== b.dataset.k
      })
      root.querySelector('#morepass')?.addEventListener('click', (e) => {
        for (const li of root.querySelectorAll('#plist .more-item')) li.hidden = false
        e.target.remove()
      })
    },
  }
}

// ---------- method ----------
export function method() {
  const rows = D.figs
    .map((f) => {
      const c = { printed: 0, measured: 0, colour: 0 }
      const walk = (x) => {
        if (Array.isArray(x)) return x.forEach(walk)
        if (x && typeof x === 'object') {
          if (isVal(x)) return void c[x.src]++
          Object.values(x).forEach(walk)
        }
      }
      walk([f.rows, f.series, f.stats, f.medians, f.groups, f.extra])
      return `<tr><th scope="row"><a href="#${f.id}">${esc(f.ref)}</a></th><td>${esc(f.title)}${f.partner ? ` <span class="tag partner">${esc(f.partner)}</span>` : ''}</td><td class="n">${c.printed || ''}</td><td class="n">${c.measured || ''}</td><td class="n">${c.colour || ''}</td></tr>`
    })
    .join('')
  return {
    title: 'Method',
    html: `<section class="band-x page-head"><h1>How this site was made</h1>
<p class="lede">Everything on this page is site text, written for this explorer. It is not WEF text.</p></section>
<section class="band-x prose">
<h2>Rules for the data</h2>
<ol>
<li><strong>No estimating or adjusting.</strong> The site does not interpolate, smooth, rebase or total anything the report does not publish.</li>
<li><strong>Printed values</strong> are numbers that appear as text in the report, in a chart label or in the body text. They are shown exactly as printed, for example <span class="v v-printed">44%</span>.</li>
<li><strong>Measured values</strong> come from charts that show a value only as a bar length or point position. The value is computed from the PDF’s vector geometry (the exact coordinates of the shape) against the chart’s printed axis. They are set in italic with a dotted underline, for example <span class="v v-measured">44.2</span>. They can differ from WEF’s own figure by up to about one point.</li>
<li><strong>Colour values</strong> come from heatmap cells that print no number. The cell colour is matched to the chart’s colour scale. They are set like measured values, with a dashed underline, for example <span class="v v-colour">24.8</span>, and are approximate.</li>
<li>Where the body text states a value that the chart only draws, the printed text value is used and the page it comes from is given in the value’s tooltip.</li>
<li><strong>Unlabelled points are left out.</strong> If a chart point carries no label tying it to a job, skill, industry or economy, it is not attributed to anything.</li>
<li><strong>Partner data</strong> (from Coursera, LinkedIn, Indeed, Handshake, ADP, BetterUp and Workhuman) is shown with its partner’s name, box number and page, and never as Future of Jobs Survey data.</li>
</ol>
<h2>Text</h2>
<p>Report text is quoted verbatim, with its page number. Text written for this site, such as notes on how to read a chart, is set in the style of this sentence’s note below and labelled <em>Site note</em>.</p>
<p class="site-note">This is a site note. Notes like this are written for the explorer, not taken from the report.</p>
<h2>Research section</h2>
<p>The <a href="#research">Research</a> tab is site editorial. It groups findings of the report into themes and links them to career theories and other research, giving a reason for each link. The report passages it quotes are verbatim and the values it shows are printed in the report; everything else in the section is the site’s reading.</p>
<h2>Names</h2>
<p>Each job, skill, trend, industry and region has one profile. Where the report labels the same thing in different words in different figures, the profile lists those labels. The site adds no synonyms of its own: search finds what the report says, allowing for small typing errors.</p>
<h2>Charts</h2>
<p>Some charts are redrawn in a different form from the report so they read well on a phone: column charts run sideways, and large small-multiple grids become tables of bars. Every chart has a table view listing each value and how it was obtained.</p>
<h2>Part II profiles</h2>
<p>The report’s ${D.P.profiles.length} profiles (${['economy', 'region', 'industry', 'cluster'].map((t) => `${D.P.profiles.filter((p) => p.type === t).length} ${t === 'cluster' ? 'industry clusters' : TYPES[t].many.toLowerCase()}`).join(', ')}; pp.119–339) share one two-page layout. Each chart is read from the same place on every profile and checked.</p>
<ul>
<li>Printed numbers are shown as printed: the four headline shares, the net differences of trends, the net growth of key roles and the upskilling shares.</li>
<li>Bars, dots and diamonds that carry no number are measured against the chart’s 0–100 track, or, for key roles, against the chart’s printed axis. For every key role, the printed net growth agrees with the measured bars and net line to within rounding.</li>
<li>The global benchmark is printed or drawn on every profile. The site checks that it is the same on all ${D.P.profiles.length} profiles and stores it once. The measured global values agree with the printed values of the same questions in Part I (Figures 1.1, 3.3, 3.6, 5.3, 5.6, 5.9, 5.10 and 5.13) to within half a point.</li>
<li>Where the report disagrees with itself, both values are kept as printed. The profiles give Data entry clerks a global net growth of −25; Figure 2.2 gives −26.</li>
<li>Four trend rows have no bar because the share is zero: one each in the Estonia and Water and waste management profiles, and two in Institutional and private investors. They are shown as 0.</li>
<li>Commercial pilots and Flight attendants appear only in the Aviation profile, which gives them no global benchmark.</li>
<li>Two fixes to the text layer of the PDF, not to its content: one subtitle’s font turns the “q” of “required” into a digit, and the long Government cluster name is printed over the first upskilling label. Both are read as they appear on the page.</li>
</ul>
<p>Rankings and comparisons put the profiles’ own values side by side. Where a profile lists only its top five skills or practices (top six roles, top three strategies), an item it does not list has no value and is left blank, never treated as zero.</p>
<p>The world map uses Natural Earth 1:110m country outlines (public domain) from the world-atlas package. Bahrain, Hong Kong SAR and Singapore are too small for these outlines and are drawn as dots.</p>
</section>
<section class="band-x"><h2>Values by figure</h2><div class="scroll"><table class="browse"><thead><tr><th scope="col">Figure</th><th scope="col">Title</th><th scope="col" class="n">Printed</th><th scope="col" class="n">Measured</th><th scope="col" class="n">Colour</th></tr></thead><tbody>${rows}</tbody></table></div></section>`,
  }
}

export function notFound(h) {
  // Suggest the closest pages: search the words of the link, without a leading type word ("economy-australi").
  const words = h.replace(/[-_+]+/g, ' ').trim().split(/\s+/)
  if (words.length > 1 && (TYPES[words[0].toLowerCase()] || ['figure', 'fig'].includes(words[0].toLowerCase()))) words.shift()
  const q = words.join(' ')
  const near = q ? searchAll(q).items.filter((x) => x.kind !== 'inprofile').slice(0, 6) : []
  return {
    title: 'Not found',
    html: `<section class="band-x page-head"><h1>Nothing here</h1><p class="lede">There is no page called “${esc(h)}”. Try the search above, or <a href="#">go to the start</a>.</p>
${near.length ? `<h2>Closest matches</h2><ul class="res-list">${near.map((x) => `<li><a href="${esc(x.href)}">${esc(x.name)}</a><span class="muted">${esc(x.sub)}</span></li>`).join('')}</ul>` : ''}</section>`,
  }
}
