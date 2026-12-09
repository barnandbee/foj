// Loads the generated JSON and builds lookups.

export const TYPES = {
  job: { one: 'Job role', many: 'Job roles', route: 'jobs' },
  skill: { one: 'Skill', many: 'Skills', route: 'skills' },
  trend: { one: 'Macrotrend', many: 'Macrotrends', route: 'trends' },
  industry: { one: 'Industry', many: 'Industries', route: 'industries' },
  region: { one: 'Region', many: 'Regions', route: 'regions' },
  economy: { one: 'Economy', many: 'Economies', route: 'economies' },
  family: { one: 'Macrotrend family', many: 'Macrotrend families', route: 'trends' },
  category: { one: 'Skill category', many: 'Skill categories', route: 'skills' },
  cluster: { one: 'Industry cluster', many: 'Industry clusters', route: 'industries' },
}

export const D = {
  figs: [],
  fig: new Map(),
  ents: [],
  ent: new Map(),
  byType: {},
  passages: [],
  pas: new Map(),
  toc: [],
  // Part II: profiles.json with label tables (dims), title template (text) and global benchmarks
  P: null,
  prof: new Map(),
  // Research section: research.json (site editorial cross-references to career theory and papers)
  R: null,
  theory: new Map(),
  paper: new Map(),
  theme: new Map(),
}

export const entHash = (id) => id.replace(':', '-')
// Entity from a hash such as "economy-australia". Typed or pasted links may differ in
// case, spacing, punctuation or accents ("economy-Australia", "economy-Türkiye"), so an
// exact miss falls back to a loose match on the id, then on the name.
const loose = (s) => s.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]/g, '')
let LOOSE = null
function looseIndex() {
  const m = new Map()
  const put = (type, k, e) => {
    const key = type + ':' + k
    if (k && !m.has(key)) m.set(key, e)
  }
  for (const e of D.ents) put(e.type, loose(e.id.slice(e.id.indexOf(':') + 1)), e)
  for (const e of D.ents) {
    put(e.type, loose(e.name), e)
    put(e.type, e.name.toLowerCase().replace(/[^a-z0-9]/g, ''), e) // earlier ids dropped accented letters
  }
  return m
}
export function hashEnt(h) {
  const i = h.indexOf('-')
  if (i < 0) return null
  const type = h.slice(0, i).toLowerCase()
  const exact = D.ent.get(type + ':' + h.slice(i + 1))
  if (exact) return exact
  LOOSE ||= looseIndex()
  return LOOSE.get(type + ':' + loose(h.slice(i + 1))) || null
}

async function getJSON(url, onBytes) {
  const res = await fetch(url)
  if (!res.ok) throw new Error(`${url}: ${res.status}`)
  if (!res.body || !onBytes) return res.json()
  const reader = res.body.getReader()
  const chunks = []
  let n = 0
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    chunks.push(value)
    n += value.length
    onBytes(value.length)
  }
  const all = new Uint8Array(n)
  let o = 0
  for (const c of chunks) {
    all.set(c, o)
    o += c.length
  }
  return JSON.parse(new TextDecoder().decode(all))
}

export async function load(progress) {
  let bytes = 0
  const tick = (n) => progress((bytes += n))
  const [figs, ents, passages, toc, P, R] = await Promise.all([
    getJSON('data/figures.json', tick),
    getJSON('data/entities.json', tick),
    getJSON('data/report/passages.json', tick),
    getJSON('data/report/toc.json', tick),
    getJSON('data/profiles.json', tick),
    getJSON('data/research.json', tick),
  ])
  D.R = R
  for (const t of R.theories) D.theory.set(t.id, t)
  for (const p of R.papers) D.paper.set(p.id, p)
  for (const t of R.themes) D.theme.set(t.id, t)
  D.P = P
  for (const p of P.profiles) D.prof.set(p.id, p)
  D.figs = figs
  for (const f of figs) D.fig.set(f.id, f)
  D.ents = ents
  for (const e of ents) {
    D.ent.set(e.id, e)
    ;(D.byType[e.type] ||= []).push(e)
  }
  D.passages = passages
  passages.forEach((p, i) => {
    p.i = i
    D.pas.set(p.id, p)
  })
  D.toc = toc
}

// The chapters a reader can open, from the contents page. Parts are headings, not chapters.
export function chapters() {
  const out = []
  for (const t of D.toc) {
    if (t.level !== 1) continue
    const key = t.num ? `chapter-${t.num}` : slug(t.title.split(':')[0])
    out.push({ ...t, key })
  }
  return out
}

export function chapterOfPassage(p) {
  return chapters().find((c) => c.title === p.chapter || String(c.num) === String(p.chapter)) || null
}

export const slug = (s) =>
  s
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[^\w\s-]/g, '')
    .trim()
    .replace(/[\s_]+/g, '-')

export function figuresOfChapter(c) {
  if (c.num) return D.figs.filter((f) => String(f.chapter) === String(c.num))
  if (/annex/i.test(c.title)) return D.figs.filter((f) => f.chapter === 'annex')
  return []
}
