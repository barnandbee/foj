// Part II: economy, region, industry and industry-cluster profiles (report pp.119-339).
import { D, TYPES, entHash } from './data.js'
import { esc, isVal, num, plural, val, valText } from './fmt.js'
import { renderChart, tableView } from './charts.js'
import { MAP_CREDIT, colourScale, drawMap, mapLegend } from './map.js'
import { wireBrowse } from './browsetable.js'

export const PTYPES = ['economy', 'region', 'industry', 'cluster']
export const PROFILE_KIND = { economy: 'Economy profile', region: 'Region profile', industry: 'Industry profile', cluster: 'Industry cluster profile' }
const PLURAL = { economy: 'economies', region: 'regions', industry: 'industries', cluster: 'industry clusters' }
const SEC_DIM = {
  trends: 'trends', roles: 'roles', core_skills: 'skills', rising_skills: 'skills', upskilling: 'upskilling', talent: 'talent',
  policy: 'policy', workforce_strategies: 'workforce_strategies', ai_strategies: 'ai_strategies', productivity: 'productivity',
}
const slug = (s) => s.toLowerCase().normalize('NFKD').replace(/[^\w\s-]/g, '').trim().replace(/[\s_-]+/g, '-')
const tail = (id) => id.slice(id.indexOf(':') + 1)
const T = (key, p) => (D.P.text[key] || '').replaceAll('{name}', p ? p.name : 'the profile')
const dims = (sec) => D.P.dims[SEC_DIM[sec]]
export const rowsOf = (p, sec) => p[sec].map((r) => ({ ...r, d: dims(sec)[r.k] }))
const profEnt = (p) => D.ent.get(p.id)
const pagesOf = (p) => `pp.${p.pages[0]}–${p.pages[1]}`
const linkP = (p) => `<a href="#${entHash(p.id)}">${esc(p.name)}</a>`
const SKILL_CATS = () => D.fig.get('fig-3-3')?.chart?.categories || ['Technology skills', 'Human-centric skills', 'Business and management skills', 'Energy and resource transition skills', 'Maker skills']
const WCATS = ['Redeployment', 'Expansion', 'Contraction']
const AICATS = ['Data and technology integration', 'Workforce and leadership capability', 'Redesign workflow and organization', 'Innovation']
const MEASURED_NOTE = 'Bar lengths and diamonds are measured from the profile chart against its 0–100 track; the profile prints no number for them.'
const TREND_NOTE = MEASURED_NOTE + ' Net values are printed.'

// ---------- virtual figures (the shape charts.js renders) ----------
function vTrends(p) {
  return {
    chart: { kind: 'bar', unit: '%', min: 0, max: 100, marker: 'global', nogroup: true },
    series: [{ key: 'share', label: p.share_label }, { key: 'global', label: 'Global share', nocol: true }, { key: 'net', label: 'Net dif.' }, { key: 'global_net', label: 'GLO dif.' }],
    rows: rowsOf(p, 'trends').map((r) => ({ label: r.d.label, entity: r.d.entity, values: { share: r.share, global: r.d.global, net: r.net, global_net: r.d.global_net } })),
  }
}
function vRoles(p) {
  return {
    chart: { kind: 'diverging', unit: '', min: p.roles_axis.min, max: p.roles_axis.max, dot: 'net', dot_style: 'line', marker: 'global_net' },
    series: [
      { key: 'displacement', label: 'Job displacement', side: 'left' },
      { key: 'creation', label: 'Job creation', side: 'right' },
      { key: 'net', label: 'Net growth' },
      { key: 'global_net', label: 'Global net growth' },
    ],
    rows: rowsOf(p, 'roles').map((r) => ({ label: r.d.label, entity: r.d.entity, values: { displacement: r.displacement, creation: r.creation, net: r.net, global_net: r.d.global_net } })),
  }
}
function vBars(p, sec, globalKey = 'global', cats = null) {
  return {
    chart: { kind: 'bar', unit: '%', min: 0, max: 100, marker: 'global', nogroup: true, ...(cats ? { category_key: 'category', categories: cats } : {}) },
    series: [{ key: 'share', label: p.share_label }, { key: 'global', label: 'Global share', nocol: true }],
    rows: rowsOf(p, sec).map((r) => ({ label: r.d.label, entity: r.d.entity, category: r.d.category, values: { share: r.share, global: r.d[globalKey] } })),
  }
}
function vStack(p, sec, globalRows) {
  const ds = dims(sec)
  const series = ds.map((d) => ({ key: slug(d.label), label: d.label }))
  const row = (label, rows) => ({ label, values: Object.fromEntries(rows.map((r) => [slug(ds[r.k].label), r.share])) })
  return { chart: { kind: 'stacked-bar', unit: '%', max: 100 }, series, rows: [row(p.name, p[sec]), row('Global', globalRows)] }
}
const upskillGlobal = () => D.P.dims.upskilling.map((d, k) => ({ k, share: d.global }))

function frame(p, key, page, fig, { sub = true, note = '', rank = '' } = {}) {
  return `<figure class="figure p2fig" id="p2-${key}">
    <figcaption><p class="fig-k">${esc(PROFILE_KIND[p.type])} · p.${page}${rank ? ` · <a href="${rank}">Rank all profiles</a>` : ''}</p>
    <h3 class="fig-t">${esc(T(key + '_title', p))}</h3>${sub && D.P.text[key + '_sub'] ? `<p class="sub">${esc(T(key + '_sub', p))}</p>` : ''}</figcaption>
    ${renderChart(fig)}
    <details class="tview"><summary>Table view: every value with its source</summary>${tableView(fig)}</details>
    ${note ? `<p class="site-note">${esc(note)}</p>` : ''}
  </figure>`
}

function tile(p, key, field, page) {
  const g = D.P.global[field]
  const x = p[field].value
  return `<div class="tile">
    <p class="tile-k">${esc(T(key + '_title', p))} <span class="pg">p.${page}</span></p>
    <p class="tile-v">${val(x, '%', T(key + '_title', p))}<span class="tile-g">Global ${val(g, '%', 'Global')}</span></p>
    <div class="tile-bar" aria-hidden="true"><i style="width:${x.v}%"></i><b style="left:${g.v}%"></b></div>
    <p class="tile-s">${esc(p[field].text)}</p>
    <p class="tile-r"><a href="#rank--${rankKey(field)}--${p.type}">Rank all ${esc(PLURAL[p.type])}</a></p>
  </div>`
}
const rankKey = (field) => ({ churn: 'churn', disruption: 'disruption', workforce_growth: 'workforce-growth', hc_constraints: 'hc-constraints' })[field]

// The full two-page profile, in the report's order.
export function profileBlock(p) {
  const [p1, p2] = p.pages
  const firstTrend = rowsOf(p, 'trends')[0]
  return `<section class="band-x p2" id="profile">
  <div class="p2-head"><h2>${esc(PROFILE_KIND[p.type])} <span class="pg">${pagesOf(p)}</span></h2>
    <p class="p2-actions"><a class="btn" href="#compare--${entHash(p.id)}">Compare with others</a> <a class="btn" href="#rank--churn--${p.type}">Rank ${esc(PLURAL[p.type])}</a></p></div>
  <div class="rowfilter"><label>Find in this profile <input type="search" id="p2find" placeholder="A trend, role, skill or practice" spellcheck="false"></label> <span class="muted" id="p2count"></span></div>
  <h3 class="p2-sec">${esc(T('notable_title', p))} <span class="pg">p.${p1}</span></h3>
  <blockquote class="quote notable">${esc(p.notable)}</blockquote>
  <div class="tiles">${tile(p, 'churn', 'churn', p1)}${tile(p, 'disruption', 'disruption', p2)}${tile(p, 'wfsize', 'workforce_growth', p2)}${tile(p, 'hc', 'hc_constraints', p2)}</div>
  ${frame(p, 'trends', p1, vTrends(p), { note: TREND_NOTE, rank: firstTrend ? `#rank--trend-${tail(firstTrend.d.entity)}--${p.type}` : '' })}
  <h3 class="p2-sec">${esc(T('jobs_title', p))}</h3>
  ${frame(p, 'roles', p1, vRoles(p), { note: 'Job creation and displacement are measured from the bar ends against the chart’s printed axis; net growth and global net growth are printed. A role with no global value has no global benchmark in the report.' })}
  <h3 class="p2-sec">${esc(T('skills_title', p))}</h3>
  <div class="panels">${frame(p, 'core', p2, vBars(p, 'core_skills', 'core_global', SKILL_CATS()), { note: MEASURED_NOTE })}${frame(p, 'rising', p2, vBars(p, 'rising_skills', 'rising_global', SKILL_CATS()), { note: MEASURED_NOTE })}</div>
  ${frame(p, 'upskilling', p2, vStack(p, 'upskilling', upskillGlobal()), { sub: false, note: 'Shares of a representative group of 100 workers, as printed in the profile.' })}
  <h3 class="p2-sec">${esc(T('strategy_title', p))}</h3>
  <div class="panels">${frame(p, 'talent', p2, vBars(p, 'talent'), { note: MEASURED_NOTE })}${frame(p, 'policy', p2, vBars(p, 'policy'), { note: MEASURED_NOTE })}</div>
  <div class="panels">${frame(p, 'wstrat', p2, vBars(p, 'workforce_strategies', 'global', WCATS), { note: 'The report draws these as dots; they are drawn here as bars. Values are measured from the dot positions.' })}${frame(p, 'aistrat', p2, vBars(p, 'ai_strategies', 'global', AICATS), { note: 'The report draws these as dots; they are drawn here as bars. Values are measured from the dot positions.' })}</div>
  ${frame(p, 'productivity', p2, vStack(p, 'productivity', D.P.global.productivity), { note: 'Segment widths are measured from the profile chart; the profile prints no number for them.' })}
  <p class="fig-foot"><span class="lab">Source</span> ${esc(D.P.source.source)}. Period: ${esc(D.P.source.period)} (User Guide, p.${D.P.source.page}).</p>
</section>`
}

export function wireProfile(root) {
  const box = root.querySelector('#p2find')
  if (!box) return
  const count = root.querySelector('#p2count')
  box.addEventListener('input', () => {
    const q = box.value.trim().toLowerCase()
    let n = 0
    for (const f of root.querySelectorAll('.p2fig')) {
      let any = false
      for (const r of f.querySelectorAll('.chart [data-label]')) {
        const hit = !q || r.dataset.label.toLowerCase().includes(q)
        r.hidden = !hit
        if (hit && q) (any = true), n++
      }
      f.classList.toggle('dim', !!q && !any)
    }
    count.textContent = q ? `${plural(n, 'row')} match` : ''
  })
}

// Text of a profile's rows, for search inside country data.
export function profileSearchText(p) {
  const out = []
  for (const sec of Object.keys(SEC_DIM)) if (sec !== 'productivity' && sec !== 'upskilling') for (const r of p[sec]) out.push(dims(sec)[r.k].label)
  return out.join(' · ')
}

// ---------- metrics: everything a profile reports that can be ranked ----------
let M = null
export function metrics() {
  if (M) return M
  const P = D.P
  const t = P.text
  const list = []
  const add = (m) => list.push(m)
  for (const [key, tk, f] of [['churn', 'churn_title', 'churn'], ['disruption', 'disruption_title', 'disruption'], ['workforce-growth', 'wfsize_title', 'workforce_growth'], ['hc-constraints', 'hc_title', 'hc_constraints']])
    add({ key, group: 'Headline figures', label: t[tk], measure: '', unit: '%', get: (p) => p[f].value, global: P.global[f], full: true })
  const byK = (sec, k, field) => (p) => p[sec].find((r) => r.k === k)?.[field]
  const trends = P.dims.trends.map((d, k) => ({ d, k })).sort((a, b) => b.d.global.v - a.d.global.v)
  for (const { d, k } of trends) add({ key: 'trend-' + tail(d.entity), group: `${t.trends_title}: share`, label: d.label, measure: 'Share of employers', unit: '%', get: byK('trends', k, 'share'), global: d.global, full: true, entity: d.entity })
  for (const { d, k } of trends) add({ key: 'trend-' + tail(d.entity) + '-net', group: `${t.trends_title}: net difference`, label: d.label, measure: 'Net dif.', unit: '', get: byK('trends', k, 'net'), global: d.global_net, full: true, diverging: true, entity: d.entity })
  const sparse = (sec, prefix, group, field, measure, globalKey = 'global', diverging = false) => {
    const ds = dims(sec)
    const used = new Set(P.profiles.flatMap((p) => p[sec].map((r) => r.k)))
    ds.map((d, k) => ({ d, k }))
      .filter(({ k }) => used.has(k))
      .sort((a, b) => a.d.label.localeCompare(b.d.label))
      .forEach(({ d, k }) => add({ key: prefix + (d.entity ? tail(d.entity) : slug(d.label)), group, label: d.label, measure, unit: diverging ? '' : '%', get: byK(sec, k, field), global: d[globalKey], full: false, diverging, entity: d.entity, sec }))
  }
  sparse('roles', 'role-', t.roles_title, 'net', 'Net growth', 'global_net', true)
  sparse('core_skills', 'core-', t.core_title, 'share', 'Share of employers', 'core_global')
  sparse('rising_skills', 'rising-', t.rising_title, 'share', 'Share of employers', 'rising_global')
  P.dims.upskilling.forEach((d, k) => add({ key: 'upskilling-' + slug(d.label), group: t.upskilling_title, label: d.label, measure: 'Share of workers', unit: '%', get: byK('upskilling', k, 'share'), global: d.global, full: true }))
  sparse('talent', 'talent-', t.talent_title, 'share', 'Share of employers')
  sparse('policy', 'policy-', t.policy_title, 'share', 'Share of employers')
  sparse('workforce_strategies', 'wstrat-', t.wstrat_title, 'share', 'Share of employers')
  sparse('ai_strategies', 'aistrat-', t.aistrat_title, 'share', 'Share of employers')
  P.dims.productivity.forEach((d, k) => add({ key: 'productivity-' + slug(d.label), group: t.productivity_title, label: d.label, measure: 'Share of reported roles', unit: '%', get: byK('productivity', k, 'share'), global: P.global.productivity.find((r) => r.k === k).share, full: true }))
  M = list
  return M
}
export const metricByKey = (key) => metrics().find((m) => m.key === key)

const TOP_N = { roles: 'six roles', core_skills: 'five skills', rising_skills: 'five skills', talent: 'five practices', policy: 'five policies', workforce_strategies: 'three strategies', ai_strategies: 'three strategies' }

function metricSelect(cur, type) {
  const groups = []
  for (const m of metrics()) {
    let g = groups.find((x) => x.name === m.group)
    if (!g) groups.push((g = { name: m.group, ms: [] }))
    g.ms.push(m)
  }
  return `<label class="msel"><span>Measure</span><select id="metric" data-type="${esc(type)}">${groups
    .map((g) => `<optgroup label="${esc(g.name)}">${g.ms.map((m) => `<option value="${esc(m.key)}" ${m.key === cur.key ? 'selected' : ''}>${esc(m.label)}</option>`).join('')}</optgroup>`)
    .join('')}</select></label>`
}

function typeSwitch(base, type, extra = '') {
  const opts = [...PTYPES, 'all']
  return `<div class="chips filters" role="group" aria-label="Profiles">${opts
    .map((t) => `<a class="${t === type ? 'on' : ''}" href="#${base}--${t}${extra}">${t === 'all' ? 'All profiles' : esc(TYPES[t].many)}</a>`)
    .join('')}</div>`
}

// ---------- rank ----------
export function rank(key, type = 'economy') {
  const m = metricByKey(key) || metrics()[0]
  if (!PTYPES.includes(type) && type !== 'all') type = 'economy'
  const pool = D.P.profiles.filter((p) => type === 'all' || p.type === type)
  const listed = pool.map((p) => ({ p, rec: m.get(p) })).filter((x) => isVal(x.rec))
  listed.sort((a, b) => b.rec.v - a.rec.v || a.p.name.localeCompare(b.p.name))
  const label = `${m.label}${m.measure ? ` · ${m.measure}` : ''}`
  const globalRow = { label: 'Global (all surveyed employers)', values: { x: m.global } }
  const rows = listed.map(({ p, rec }) => ({ label: p.name, entity: p.id, values: { x: rec } }))
  if (isVal(m.global)) {
    const i = rows.findIndex((r) => r.values.x.v < m.global.v)
    rows.splice(i < 0 ? rows.length : i, 0, globalRow)
  }
  const vals = listed.map((x) => x.rec.v).concat(isVal(m.global) ? [m.global.v] : [])
  const fig = {
    chart: { kind: 'bar', unit: m.unit, min: m.diverging ? Math.min(0, ...vals) : 0, max: m.diverging ? Math.max(0, ...vals) : Math.max(100, ...vals) > 100 ? Math.max(...vals) : m.unit === '%' ? Math.min(100, Math.ceil(Math.max(...vals) / 10) * 10 || 10) : Math.max(...vals), highlight: globalRow.label, nogroup: true },
    series: [{ key: 'x', label }],
    rows,
  }
  const cover = m.full
    ? `Every ${type === 'all' ? 'profile' : TYPES[type].one.toLowerCase() + ' profile'} reports this value.`
    : `Listed among the top ${TOP_N[m.sec]} in ${listed.length} of ${pool.length} ${type === 'all' ? 'profiles' : PLURAL[type]}. Profiles that do not list it give no value for it, so they are not shown.`
  const scale = colourScale(listed.filter((x) => x.p.type === 'economy').map((x) => x.rec.v), m.diverging)
  const showMap = (type === 'economy' || type === 'all') && listed.some((x) => x.p.type === 'economy')
  const ent = m.entity && D.ent.get(m.entity)
  return {
    title: `Rank: ${m.label}`,
    html: `<section class="band-x page-head"><p class="kicker"><a href="#economies">Economies</a> · Rank</p><h1>${esc(m.label)}</h1>
<p class="lede">${esc(m.group)}${m.measure ? ` · ${esc(m.measure)}` : ''}. ${esc(cover)}</p>
${ent ? `<p class="also">Profile: <a href="#${entHash(ent.id)}">${esc(ent.name)}</a></p>` : ''}
<div class="rank-ctl">${metricSelect(m, type)}${typeSwitch('rank--' + m.key, type)}</div></section>
${showMap ? `<section class="band-x"><div class="mapbox" id="map"></div>${mapLegend(scale, m.unit, label)}<p class="site-note">${esc(MAP_CREDIT)}</p></section>` : ''}
<section class="band-x">${listed.length ? renderChart(fig) : '<p>No profile of this kind lists this item.</p>'}
<details class="tview"><summary>Table view: every value with its source</summary>${tableView(fig)}</details>
<p class="site-note">Each value comes from its profile page (pp.119–339). The global value is the benchmark printed or drawn on every profile. ${m.unit === '%' && !m.diverging && rows.some((r) => r.values.x.src === 'measured') ? 'Italic values are measured from the profile charts and are not printed in the report.' : ''}</p></section>`,
    after: (root) => {
      root.querySelector('#metric')?.addEventListener('change', (e) => (location.hash = `rank--${e.target.value}--${e.target.dataset.type}`))
      const el = root.querySelector('#map')
      if (el) drawMap(el, listed.filter((x) => x.p.type === 'economy').map((x) => ({ name: x.p.name, href: entHash(x.p.id), rec: x.rec, label })), scale, m.unit)
    },
  }
}

// ---------- economies ----------
export function economies() {
  const ps = D.P.profiles.filter((p) => p.type === 'economy')
  const heads = [['churn', 'churn_title', 'churn'], ['disruption', 'disruption_title', 'disruption'], ['workforce_growth', 'wfsize_title', 'workforce-growth'], ['hc_constraints', 'hc_title', 'hc-constraints']]
  const head = `<tr><th scope="col" data-sort="name" aria-sort="ascending"><button type="button">Economy</button></th>${heads.map(([f, tk, rk], i) => `<th scope="col" class="n" data-sort="c${i}"><button type="button">${esc(D.P.text[tk])}</button><a class="fref" href="#rank--${rk}--economy">Rank</a></th>`).join('')}<th scope="col" class="n">Pages</th></tr>`
  const rows = ps
    .map((p) => `<tr data-name="${esc(p.name.toLowerCase())}" data-group="" ${heads.map(([f], i) => `data-c${i}="${p[f].value.v}"`).join(' ')}><th scope="row"><a href="#${entHash(p.id)}">${esc(p.name)}</a></th>${heads.map(([f, tk]) => `<td class="n">${val(p[f].value, '%', `${p.name}: ${D.P.text[tk]}`)}</td>`).join('')}<td class="n">${p.pages[0]}–${p.pages[1]}</td></tr>`)
    .join('')
  const glob = `<tr class="hl"><th scope="row">Global</th>${heads.map(([f]) => `<td class="n">${val(D.P.global[f], '%', 'Global')}</td>`).join('')}<td></td></tr>`
  const m = metricByKey('churn')
  const scale = colourScale(ps.map((p) => p.churn.value.v), false)
  const others = ['region', 'industry', 'cluster'].map((t) => `<a href="#rank--churn--${t}">${esc(TYPES[t].many)}</a>`).join(' · ')
  return {
    title: 'Economies',
    html: `<section class="band-x page-head"><h1>Economies</h1>
<p class="lede">${ps.length} economy profiles from Part II of the report (pp.119–228), each with the same two pages of survey results. Select an economy for its profile, or a column heading to sort.</p>
<p class="also">Also profiled: ${(D.byType.region || []).length} regions, ${(D.byType.industry || []).filter((e) => e.profile).length} industries and ${(D.byType.cluster || []).filter((e) => e.profile).length} industry clusters. Rank them: ${others}. <a href="#compare">Compare profiles side by side</a>.</p>
<div class="rank-ctl">${metricSelect(m, 'economy')}</div></section>
<section class="band-x"><h2 class="map-h">${esc(m.label)}</h2><div class="mapbox" id="map"></div>${mapLegend(scale, '%', m.label)}<p class="site-note">${esc(MAP_CREDIT)} Choose a measure above to rank and map all economies on it.</p></section>
<section class="band-x"><div class="rowfilter"><label>Filter <input type="search" id="bfilter" placeholder="Type part of a name" spellcheck="false"></label></div>
<div class="scroll"><table class="browse" id="btable"><thead>${head}</thead><tbody>${rows}</tbody><tfoot>${glob}</tfoot></table></div>
<p class="site-note">All four values are printed in each profile. The global row is the benchmark printed on every profile.</p></section>`,
    after: (root) => {
      wireBrowse(root)
      root.querySelector('#metric').addEventListener('change', (e) => (location.hash = `rank--${e.target.value}--economy`))
      drawMap(root.querySelector('#map'), ps.map((p) => ({ name: p.name, href: entHash(p.id), rec: p.churn.value, label: m.label })), scale, '%')
    },
  }
}

// ---------- compare ----------
const CMP_MAX = 4
export function compare(ids) {
  const ps = ids.map((id) => D.prof.get(id)).filter(Boolean).slice(0, CMP_MAX)
  const hashOf = (list) => (list.length ? 'compare--' + list.map((p) => entHash(p.id)).join('--') : 'compare')
  const picker = `<div class="cmp-pick">${ps.map((p, i) => `<span class="cmp-chip" style="--c:var(--s${i + 1})"><i class="key key-dot"></i>${linkP(p)} <a class="x" href="#${hashOf(ps.filter((q) => q !== p))}" aria-label="Remove ${esc(p.name)}">×</a></span>`).join('')}
  ${ps.length < CMP_MAX ? `<label class="cmp-add"><span class="vh">Add a profile</span><input id="cmpadd" list="cmplist" placeholder="Add a profile" spellcheck="false"><datalist id="cmplist">${D.P.profiles.filter((p) => !ps.includes(p)).map((p) => `<option value="${esc(p.name)}">${esc(PROFILE_KIND[p.type])}</option>`).join('')}</datalist></label>` : ''}</div>`
  const head = `<section class="band-x page-head"><p class="kicker"><a href="#economies">Economies</a> · Compare</p><h1>Compare profiles</h1>
<p class="lede">Up to ${CMP_MAX} economy, region, industry or industry-cluster profiles side by side, with the global benchmark.</p>${picker}</section>`
  const after = (root) => {
    const inp = root.querySelector('#cmpadd')
    if (!inp) return
    const go = () => {
      const p = D.P.profiles.find((x) => x.name.toLowerCase() === inp.value.trim().toLowerCase())
      if (p) location.hash = hashOf([...ps, p])
    }
    inp.addEventListener('change', go)
    inp.addEventListener('keydown', (e) => e.key === 'Enter' && go())
  }
  if (ps.length < 2)
    return { title: 'Compare', html: head + `<section class="band-x"><p>Add ${ps.length ? 'at least one more profile' : 'two or more profiles'} to compare them. Profiles also have a “Compare with others” button.</p></section>`, after }
  const colour = (i) => `var(--s${i + 1})`
  const unitOf = (m) => m.unit
  // headline and full metrics as a table
  const fullRows = (ms) =>
    ms
      .map((m) => `<tr><th scope="row">${esc(m.label)}</th>${ps.map((p) => `<td class="n">${val(m.get(p), unitOf(m), `${p.name}: ${m.label}`)}</td>`).join('')}<td class="n">${val(m.global, unitOf(m), `Global: ${m.label}`)}</td></tr>`)
      .join('')
  const colHead = `<tr><th scope="col"></th>${ps.map((p, i) => `<th scope="col" class="n"><i class="key key-dot" style="--c:${colour(i)}"></i>${esc(p.name)}</th>`).join('')}<th scope="col" class="n">Global</th></tr>`
  const ms = metrics()
  const table = (title, sel, note = '') => `<h3 class="p2-sec">${esc(title)}</h3><div class="scroll"><table class="browse cmp"><thead>${colHead}</thead><tbody>${fullRows(ms.filter(sel))}</tbody></table></div>${note ? `<p class="site-note">${esc(note)}</p>` : ''}`
  // trends as dots: one series per profile, global as the diamond
  const trendFig = (field, globalField, unit, min, max) => ({
    chart: { kind: 'strip', unit, min, max, marker: 'global' },
    series: [...ps.map((p, i) => ({ key: 'p' + i, label: p.name })), { key: 'global', label: 'Global', column: false }],
    rows: D.P.dims.trends
      .map((d, k) => ({ d, k }))
      .sort((a, b) => b.d.global.v - a.d.global.v)
      .map(({ d, k }) => ({ label: d.label, entity: d.entity, values: Object.fromEntries([...ps.map((p, i) => ['p' + i, p.trends.find((r) => r.k === k)?.[field]]), ['global', d[globalField]]]) })),
  })
  // top-N lists: the union of items, blank where a profile does not list the item
  const unionTable = (sec, field, globalKey, title) => {
    const ds = dims(sec)
    const ks = [...new Set(ps.flatMap((p) => p[sec].map((r) => r.k)))]
    ks.sort((a, b) => ps.filter((p) => p[sec].some((r) => r.k === b)).length - ps.filter((p) => p[sec].some((r) => r.k === a)).length || ds[a].label.localeCompare(ds[b].label))
    const unit = sec === 'roles' ? '' : '%'
    const body = ks
      .map((k) => {
        const d = ds[k]
        const lab = d.entity && D.ent.has(d.entity) ? `<a href="#${entHash(d.entity)}">${esc(d.label)}</a>` : esc(d.label)
        return `<tr><th scope="row">${lab}</th>${ps.map((p) => {
          const r = p[sec].find((x) => x.k === k)
          return `<td class="n">${r ? val(r[field], unit, `${p.name}: ${d.label}`) : '<span class="v v-none" title="Not listed">·</span>'}</td>`
        }).join('')}<td class="n">${val(d[globalKey], unit, `Global: ${d.label}`)}</td></tr>`
      })
      .join('')
    return `<div><h3 class="p2-sec">${esc(title)}</h3><div class="scroll"><table class="browse cmp"><thead>${colHead}</thead><tbody>${body}</tbody></table></div></div>`
  }
  const stack = (sec, globalRows) => {
    const ds = dims(sec)
    const series = ds.map((d) => ({ key: slug(d.label), label: d.label }))
    const row = (label, rows) => ({ label, values: Object.fromEntries(rows.map((r) => [slug(ds[r.k].label), r.share])) })
    const fig = { chart: { kind: 'stacked-bar', unit: '%', max: 100 }, series, rows: [...ps.map((p) => row(p.name, p[sec])), row('Global', globalRows)] }
    return renderChart(fig) + `<details class="tview"><summary>Table view</summary>${tableView(fig)}</details>`
  }
  const t = D.P.text
  return {
    title: `Compare: ${ps.map((p) => p.name).join(', ')}`,
    html:
      head +
      `<section class="band-x p2">
${table('Headline figures', (m) => m.group === 'Headline figures')}
<h3 class="p2-sec">${esc(t.trends_title)}: share of employers</h3>${renderChart(trendFig('share', 'global', '%', 0, 100))}
<h3 class="p2-sec">${esc(t.trends_title)}: net difference</h3>${renderChart(trendFig('net', 'global_net', '', -100, 100))}
<p class="site-note">Shares are measured from each profile’s bars; net differences are printed. The diamond is the global benchmark.</p>
${unionTable('roles', 'net', 'global_net', `${t.roles_title}: net growth`)}
<div class="panels">${unionTable('core_skills', 'share', 'core_global', t.core_title)}${unionTable('rising_skills', 'share', 'rising_global', t.rising_title)}</div>
<h3 class="p2-sec">${esc(t.upskilling_title)}</h3>${stack('upskilling', upskillGlobal())}
<div class="panels">${unionTable('talent', 'share', 'global', t.talent_title)}${unionTable('policy', 'share', 'global', t.policy_title)}</div>
<div class="panels">${unionTable('workforce_strategies', 'share', 'global', t.wstrat_title)}${unionTable('ai_strategies', 'share', 'global', t.aistrat_title)}</div>
<h3 class="p2-sec">${esc(t.productivity_title)}</h3>${stack('productivity', D.P.global.productivity)}
<p class="site-note">A dot (·) means the profile does not list that item among its top ${esc('five (six roles, three strategies)')}; the report gives no value for it there. Lists are ordered by how many of the compared profiles list each item.</p>
</section>`,
    after,
  }
}

// ---------- on entity pages: where a trend, skill or role appears in the profiles ----------
export function inProfiles(e) {
  const ms = metrics().filter((m) => m.entity === e.id)
  if (!ms.length) return ''
  const blocks = ms
    .map((m) => {
      const ps = D.P.profiles.filter((p) => p.type === 'economy').map((p) => ({ p, rec: m.get(p) })).filter((x) => isVal(x.rec)).sort((a, b) => b.rec.v - a.rec.v)
      const all = D.P.profiles.filter((p) => isVal(m.get(p))).length
      const top = ps.slice(0, 5)
      return `<div class="inp"><h3>${esc(m.group)}${m.measure ? ` <span class="muted">· ${esc(m.measure)}</span>` : ''}</h3>
        <p>${m.full ? `Reported in all ${D.P.profiles.length} profiles.` : `Listed in ${all} of ${D.P.profiles.length} profiles (${ps.length} of 55 economies).`} Global: ${val(m.global, m.unit, 'Global')}</p>
        ${top.length ? `<ol class="plain">${top.map((x) => `<li>${linkP(x.p)} ${val(x.rec, m.unit, `${x.p.name}: ${m.label}`)}</li>`).join('')}</ol>` : ''}
        <p><a href="#rank--${m.key}--economy">Rank ${m.full ? 'all' : 'these'} economies${ps.length ? ' on a map' : ''}</a> · <a href="#rank--${m.key}--all">all profiles</a></p></div>`
    })
    .join('')
  return `<section class="band-x"><h2>In the economy, region and industry profiles</h2><div class="inp-grid">${blocks}</div><p class="site-note">Highest economies first. Values are as shown in each profile (Part II).</p></section>`
}
