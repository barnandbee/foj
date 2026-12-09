// Typo-tolerant search over entities, figures and report passages (MiniSearch).
import MiniSearch from 'minisearch'
import { D, TYPES, entHash } from './data.js'
import { esc } from './fmt.js'
import { PROFILE_KIND, profileSearchText } from './part2.js'

let EIX
let PIX

const fuzzy = (term) => (term.length > 5 ? 0.25 : term.length > 3 ? 1 : false)
// Prefix matching only for the word being typed, and only once it has three letters.
const prefix = (term, i, terms) => i === terms.length - 1 && term.length >= 3
const opts = { prefix, fuzzy, combineWith: 'AND' }

export function buildIndex() {
  EIX = new MiniSearch({
    fields: ['name', 'alt', 'body'],
    storeFields: ['kind', 'name', 'sub', 'href'],
    searchOptions: { ...opts, boost: { name: 4, alt: 2 } },
  })
  const docs = []
  for (const e of D.ents) {
    const extra = [e.category, e.family, e.full_name].filter(Boolean)
    // Part II: a profile is found by what it lists (trends, roles, skills, practices) and its notable trends text
    const prof = D.prof.get(e.id)
    docs.push({
      id: e.id,
      kind: e.type,
      name: e.name,
      alt: [...(e.labels || []), e.full_name || '', e.short_src === 'wef' ? e.short : ''].join(' · '),
      body: prof ? `${profileSearchText(prof)} · ${prof.notable}` : '',
      sub: [TYPES[e.type].one, ...extra.slice(0, 1), prof && e.type !== 'economy' ? PROFILE_KIND[prof.type] : ''].filter(Boolean).join(' · '),
      href: '#' + entHash(e.id),
    })
  }
  for (const f of D.figs) {
    docs.push({
      id: f.id,
      kind: 'figure',
      name: `${f.ref} ${f.title}`,
      alt: [f.box, f.partner].filter(Boolean).join(' '),
      body: f.subtitle || '',
      sub: `${f.ref.split(' ')[0]} · p.${f.page}${f.partner ? ' · ' + f.partner + ' data' : ''}`,
      href: '#' + f.id,
    })
  }
  // Research section (site editorial): themes, career theories and papers
  for (const t of D.R.themes) docs.push({ id: 'theme:' + t.id, kind: 'theme', name: t.title, alt: '', body: t.intro, sub: 'Research theme', href: '#research--' + t.id })
  for (const t of D.R.theories) {
    docs.push({
      id: 'theory:' + t.id,
      kind: 'theory',
      name: t.name,
      alt: t.theorists,
      body: [t.concepts, t.summary].filter(Boolean).join(' · '),
      sub: ['Career theory', D.R.families[String(t.family)]].filter(Boolean).join(' · '),
      href: '#theory-' + t.id,
    })
  }
  for (const p of D.R.papers) docs.push({ id: 'paper:' + p.id, kind: 'paper', name: p.title, alt: p.who, body: [p.where, p.year].filter(Boolean).join(' '), sub: `${p.who} (${p.year})`, href: '#research--papers--' + p.id })
  EIX.addAll(docs)
  PIX = new MiniSearch({ fields: ['text'], storeFields: [], searchOptions: { ...opts, fuzzy: (t) => (t.length > 5 ? 0.2 : false) } })
  PIX.addAll(D.passages.filter((p) => p.kind !== 'heading').map((p) => ({ id: p.id, text: p.text })))
}

function run(ix, q) {
  let r = ix.search(q)
  if (!r.length && /\s/.test(q.trim())) r = ix.search(q, { combineWith: 'OR' })
  return r
}

export function searchAll(q) {
  q = q.trim()
  if (!q) return { items: [], passages: [] }
  const phrase = q.toLowerCase()
  const exact = (s) => (s.toLowerCase().includes(phrase) ? 1 : 0)
  // A profile matched only on what it lists (not its name) goes in its own group, after the name matches.
  const items = run(EIX, q)
    .map((r) => (PROFILE_TYPES.has(r.kind) && !Object.values(r.match).some((f) => f.includes('name') || f.includes('alt')) ? { ...r, kind: 'inprofile' } : r))
    .sort((a, b) => exact(b.name) - exact(a.name) || b.score - a.score)
  const passages = run(PIX, q)
    .map((r) => {
      const p = D.pas.get(r.id)
      return { p, terms: r.terms, score: r.score, exact: exact(p.text) }
    })
    .sort((a, b) => b.exact - a.exact || b.score - a.score)
  return { items, passages }
}

// A short excerpt around the first matched term, with matches marked. Text is escaped first.
export function snippet(text, terms, width = 240) {
  const words = [...new Set(terms)].filter(Boolean).sort((a, b) => b.length - a.length)
  if (!words.length) return esc(text.slice(0, width)) + (text.length > width ? '…' : '')
  const re = new RegExp(`(?<![\\p{L}\\p{N}])(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`, 'giu')
  const m = re.exec(text)
  let a = 0
  if (m && m.index > width / 3) {
    a = text.lastIndexOf(' ', m.index - width / 3)
    if (a < 0) a = 0
  }
  let b = Math.min(text.length, a + width)
  if (b < text.length) {
    const sp = text.indexOf(' ', b)
    b = sp < 0 ? text.length : sp
  }
  const part = text.slice(a, b)
  const out = []
  let last = 0
  re.lastIndex = 0
  for (const mm of part.matchAll(re)) {
    out.push(esc(part.slice(last, mm.index)), '<mark>', esc(mm[0]), '</mark>')
    last = mm.index + mm[0].length
  }
  out.push(esc(part.slice(last)))
  return (a > 0 ? '…' : '') + out.join('') + (b < text.length ? '…' : '')
}

export const KIND_LABEL = {
  ...Object.fromEntries(Object.entries(TYPES).map(([k, t]) => [k, t.many])),
  figure: 'Figures and tables',
  inprofile: 'Profiles that list it',
  theme: 'Research themes',
  theory: 'Career theories',
  paper: 'Papers and reports',
}
export const KIND_ORDER = ['job', 'skill', 'trend', 'economy', 'industry', 'region', 'family', 'category', 'cluster', 'figure', 'inprofile', 'theme', 'theory', 'paper']
const PROFILE_TYPES = new Set(['economy', 'region', 'industry', 'cluster'])

export const queryHash = (q) =>
  'search-' +
  q
    .trim()
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, '-')
    .replace(/^-|-$/g, '')
export const hashQuery = (h) => decodeURIComponent(h.replace(/^search-?/, '')).replace(/-/g, ' ')

// The instant dropdown under a search box.
export function attachDropdown(input, dd, onPick) {
  let sel = -1
  let items = []
  const close = () => {
    dd.hidden = true
    input.setAttribute('aria-expanded', 'false')
    sel = -1
  }
  const paint = () => {
    for (const [i, el] of [...dd.querySelectorAll('[role=option]')].entries()) el.classList.toggle('sel', i === sel)
    const cur = dd.querySelectorAll('[role=option]')[sel]
    if (cur) {
      cur.scrollIntoView({ block: 'nearest' })
      input.setAttribute('aria-activedescendant', cur.id)
    }
  }
  const update = () => {
    const q = input.value
    if (!q.trim()) return close()
    const { items: hits, passages } = searchAll(q)
    const groups = {}
    for (const h of hits) (groups[h.kind] ||= []).push(h)
    let html = ''
    items = []
    let n = 0
    for (const k of KIND_ORDER) {
      const g = (groups[k] || []).slice(0, ['figure', 'inprofile', 'theme', 'theory', 'paper'].includes(k) ? 3 : 4)
      if (!g.length || n >= 12) continue
      html += `<div class="dd-g">${esc(KIND_LABEL[k])}</div>`
      for (const h of g) {
        html += `<a role="option" id="opt-${items.length}" href="${esc(h.href)}" class="dd-i"><span class="dd-n">${esc(h.name)}</span><span class="dd-s">${esc(h.sub)}</span></a>`
        items.push(h.href)
        n++
      }
    }
    const qh = '#' + queryHash(q)
    html += `<a role="option" id="opt-${items.length}" href="${esc(qh)}" class="dd-i dd-all"><span class="dd-n">${passages.length ? `${passages.length.toLocaleString('en-GB')} report ${passages.length === 1 ? 'passage matches' : 'passages match'} “${esc(q.trim())}”` : `No report passages match “${esc(q.trim())}”`}</span><span class="dd-s">See all results</span></a>`
    items.push(qh)
    if (!hits.length && !passages.length) html = `<p class="dd-empty">Nothing matches “${esc(q.trim())}”. Try fewer or shorter words.</p>` + html.slice(html.indexOf('<a role="option"'))
    dd.innerHTML = html
    dd.hidden = false
    input.setAttribute('aria-expanded', 'true')
    sel = -1
  }
  input.addEventListener('input', update)
  input.addEventListener('focus', () => input.value.trim() && update())
  input.addEventListener('keydown', (e) => {
    if (dd.hidden) return
    if (e.key === 'ArrowDown') {
      sel = Math.min(items.length - 1, sel + 1)
      paint()
      e.preventDefault()
    } else if (e.key === 'ArrowUp') {
      sel = Math.max(-1, sel - 1)
      paint()
      e.preventDefault()
    } else if (e.key === 'Escape') close()
    else if (e.key === 'Enter' && sel >= 0) {
      e.preventDefault()
      location.hash = items[sel]
      close()
      onPick?.()
    }
  })
  input.form?.addEventListener('submit', (e) => {
    e.preventDefault()
    if (!input.value.trim()) return
    location.hash = '#' + queryHash(input.value)
    close()
    onPick?.()
  })
  dd.addEventListener('click', (e) => {
    if (e.target.closest('a')) {
      close()
      onPick?.()
    }
  })
  document.addEventListener('pointerdown', (e) => {
    if (!input.form.contains(e.target)) close()
  })
}
