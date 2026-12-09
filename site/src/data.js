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
}

export const entHash = (id) => id.replace(':', '-')
export function hashEnt(h) {
  const i = h.indexOf('-')
  if (i < 0) return null
  const id = h.slice(0, i) + ':' + h.slice(i + 1)
  return D.ent.get(id) || null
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
  const [figs, ents, passages, toc, P] = await Promise.all([
    getJSON('data/figures.json', tick),
    getJSON('data/entities.json', tick),
    getJSON('data/report/passages.json', tick),
    getJSON('data/report/toc.json', tick),
    getJSON('data/profiles.json', tick),
  ])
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
