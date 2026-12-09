// Research section: career theories and other research, cross-referenced to the report.
// Everything here except quoted report text and printed values is site editorial.
import { D, TYPES, entHash } from './data.js'
import { esc, val } from './fmt.js'

const R = () => D.R
export const theoryHash = (id) => 'theory-' + id
export const themeHash = (id) => 'research--' + id
export const paperHash = (id) => 'research--papers--' + id

const familyName = (t) => R().families[String(t.family)] || ''
const theoryLink = (t) => `<a href="#${theoryHash(t.id)}">${esc(t.name)}</a>`
const themeLink = (t) => `<a href="#${themeHash(t.id)}">${esc(t.title)}</a>`
const entLink = (e) => `<a href="#${entHash(e.id)}">${esc(e.name)}</a>`
const ext = (url, text) => `<a href="${esc(url)}" rel="noopener">${text}</a>`
const ED_NOTE = 'The theme summaries and the reasons given for each link are written for this site. They are the site’s reading of where career theory and other research connect with the report, not WEF text.'

// Reverse lookups, built on first use.
let IX = null
function ix() {
  if (IX) return IX
  const add = (m, k, v) => (m.get(k) || m.set(k, []).get(k)).push(v)
  IX = { theoryThemes: new Map(), paperThemes: new Map(), theorySkills: new Map(), entThemes: new Map(), figThemes: new Map() }
  for (const th of R().themes) {
    for (const x of th.theories) add(IX.theoryThemes, x.id, { theme: th, why: x.why })
    for (const x of th.papers) add(IX.paperThemes, x.id, { theme: th, why: x.why })
    for (const id of th.report.entities) add(IX.entThemes, id, th)
    for (const id of th.report.figures) add(IX.figThemes, id, th)
  }
  for (const s of R().skills) for (const l of s.links) add(IX.theorySkills, l.theory, { skill: s.skill, concept: l.concept, why: l.why })
  return IX
}
const isLinked = (id) => ix().theoryThemes.has(id) || ix().theorySkills.has(id)

// Reading notes on a theory, from the confidence the owner's collated notes give it.
function flag(t) {
  if (!t.summary) return 'MARCR lists this theory, but no summary of it has been confirmed yet.'
  if (t.confidence === 'low') return 'This summary has not yet been checked against the original source. Treat it as a starting point for reading.'
  if (t.confidence === 'medium') return 'Some details of the reference have not yet been checked against the original source.'
  return ''
}
const unchecked = (t) => (!t.summary || t.confidence === 'low' ? '<span class="tag warn">Summary unchecked</span>' : '')

function cite(p, { link = true } = {}) {
  const title = `<cite>${esc(p.title)}</cite>`
  return `${esc(p.who)} (${esc(p.year)}) ${p.url && link ? ext(p.url, title) : title}${p.where ? `. ${esc(p.where)}` : ''}.`
}

function quotes(ids) {
  return ids
    .map((id) => D.pas.get(id))
    .filter(Boolean)
    .map((p) => `<p class="quote">${esc(p.text)} <a class="pg" href="#${p.id}">p.${p.page}</a></p>`)
    .join('')
}

function entChips(ids) {
  const es = ids.map((id) => D.ent.get(id)).filter(Boolean)
  return es.length ? `<p class="chips r-ents">${es.map((e) => `<a href="#${entHash(e.id)}">${esc(e.name)} <span class="count">${esc(TYPES[e.type].one)}</span></a>`).join('')}</p>` : ''
}

const head = (crumbs, title, lede = '') => `<section class="band-x page-head">
  <p class="kicker">${crumbs}</p>
  <h1>${esc(title)}</h1>
  ${lede}
</section>`

// ---------- overview ----------
function skillValue(figId, key, entId, label) {
  const f = D.fig.get(figId)
  const r = f?.rows.find((x) => x.entity === entId)
  return r ? val(r.values[key], '%', `${label}: ${f.ref}`) : val(null)
}

export function research() {
  const { themes, theories, papers, skills, gaps, source } = R()
  const linkedT = theories.filter((t) => isLinked(t.id)).length
  const linkedP = papers.filter((p) => ix().paperThemes.has(p.id)).length
  const cards = themes
    .map((t) => `<article class="r-card"><h3>${themeLink(t)}</h3><p>${esc(t.intro)}</p><p class="r-meta">${t.theories.length} theories · ${t.papers.length} papers · ${t.report.passages.length + t.report.figures.length} report references</p></article>`)
    .join('')
  const f33 = D.fig.get('fig-3-3')
  const f36 = D.fig.get('fig-3-6')
  const rows = skills
    .map((s) => {
      const e = D.ent.get(s.skill)
      if (!e) return ''
      const links = s.links
        .map((l) => {
          const t = D.theory.get(l.theory)
          return `<li>${esc(l.concept)} <span class="muted">· ${theoryLink(t)}</span></li>`
        })
        .join('')
      return `<tr><th scope="row">${entLink(e)}</th><td class="n">${skillValue('fig-3-3', 'share', e.id, e.name)}</td><td class="n">${skillValue('fig-3-6', 'increasing', e.id, e.name)}</td><td><ul class="r-concepts">${links}</ul></td></tr>`
    })
    .join('')
  const gapHTML = gaps
    .map((g) => `<article class="r-gap"><h3>${esc(g.title)}</h3>${quotes(g.passages)}${entChips(g.entities)}</article>`)
    .join('')
  return {
    title: 'Career theory and research',
    html: `${head(
      'Research',
      'Career theory and research',
      `<p class="lede">Where career theories and other research on work, skills and guidance connect with the themes of the Future of Jobs Report 2027. Each theme quotes the report, then lists theories and papers that help read it.</p>
  <p class="facts"><span><strong>${themes.length}</strong> themes</span><span><a href="#research--theories"><strong>${theories.length}</strong> career theories</a></span><span><a href="#research--papers"><strong>${papers.length}</strong> papers and reports</a></span></p>
  <p class="site-note">This section is site editorial. The themes, and the links between them and the report, are the site’s reading of where career theory and other research connect with the report, not WEF text. Theory summaries and notes were collated by the site owner from the sources listed. Report text is quoted verbatim with its page number; values are as printed in the report.</p>`,
    )}
<section class="band-x"><h2>Themes</h2><div class="r-grid">${cards}</div></section>
<section class="band-x tint"><h2>Skills and career theory</h2>
<p class="r-intro">Skills from the report that career theories also name or describe, in their own terms. The values are the report’s.</p>
<div class="scroll"><table class="summary stack r-skills"><thead><tr><th scope="col">Skill in the report</th><th scope="col" class="n">Core skill in 2027 <span class="th-sub"><a href="#fig-3-3">${esc(f33?.ref || 'Figure 3.3')}</a>, share of employers</span></th><th scope="col" class="n">Expected to increase by 2032 <span class="th-sub"><a href="#fig-3-6">${esc(f36?.ref || 'Figure 3.6')}</a>, share of employers</span></th><th scope="col">Related ideas in career theory</th></tr></thead><tbody>${rows}</tbody></table></div>
<p class="site-note">The pairing of report skills with theory concepts is the site’s. Open a theory or a skill to see why each pair is made.</p></section>
<section class="band-x"><h2>Less covered here</h2>
<p class="r-intro">The report gives weight to these themes, but the theories and papers collected here say little about them.</p>
<div class="r-grid">${gapHTML}</div></section>
<section class="band-x"><h2>Sources</h2><ul class="plain r-src">
<li><a href="#research--theories">All ${theories.length} career theories</a>, grouped into ${Object.keys(R().families).length} families. ${linkedT} are linked to the report. ${esc(source.theories)} ${ext(source.theories_url, 'MARCR: Career theories and theorists')}</li>
<li><a href="#research--papers">All ${papers.length} papers and reports</a>. ${linkedP} are linked to the report. ${esc(source.papers)}</li>
</ul></section>`,
  }
}

// ---------- theme ----------
export function theme(th) {
  const { themes } = R()
  const i = themes.indexOf(th)
  const figs = th.report.figures.map((id) => D.fig.get(id)).filter(Boolean)
  const tl = th.theories
    .map((x) => {
      const t = D.theory.get(x.id)
      return `<li><h3>${theoryLink(t)}${unchecked(t)}</h3><p class="r-meta">${esc(t.theorists)} · ${esc(familyName(t))}</p><p>${esc(x.why)}</p></li>`
    })
    .join('')
  const pl = th.papers
    .map((x) => {
      const p = D.paper.get(x.id)
      return `<li><p class="r-cite">${cite(p)}</p><p>${esc(x.why)}</p></li>`
    })
    .join('')
  const prev = themes[i - 1]
  const next = themes[i + 1]
  return {
    title: th.title,
    html: `${head(`<a href="#research">Research</a> · Theme ${i + 1} of ${themes.length}`, th.title, `<p class="lede">${esc(th.intro)}</p><p class="site-note">${ED_NOTE}</p>`)}
<section class="band-x tint"><h2>In the report</h2>
${quotes(th.report.passages)}
${figs.length ? `<h3>Figures</h3><ul class="plain r-figs">${figs.map((f) => `<li><a href="#${f.id}">${esc(f.ref)}</a> ${esc(f.title)} <span class="muted">p.${f.page}</span></li>`).join('')}</ul>` : ''}
${entChips(th.report.entities)}</section>
<section class="band-x"><div class="r-two">
${tl ? `<div><h2>Career theories <span class="count">${th.theories.length}</span></h2><ol class="r-list">${tl}</ol></div>` : ''}
${pl ? `<div><h2>Papers and reports <span class="count">${th.papers.length}</span></h2><ol class="r-list">${pl}</ol></div>` : ''}
</div></section>
<nav class="band-x prevnext" aria-label="Themes">${prev ? `<a href="#${themeHash(prev.id)}">← ${esc(prev.title)}</a>` : '<a href="#research">← All themes</a>'}${next ? `<a href="#${themeHash(next.id)}">${esc(next.title)} →</a>` : '<a href="#research">All themes →</a>'}</nav>`,
  }
}

// ---------- theory ----------
// Where a theory's summary and notes come from: the owner collated them from MARCR and the sources listed.
function sourceNote(t) {
  const marcr = t.source === 'marcr' ? 'the MARCR list of career theories' : ''
  if (!t.summary) return `The name, family and theorists come from ${marcr || 'the site owner’s reading'}.`
  const from = [marcr, t.ref || t.links?.length ? 'the sources listed here' : ''].filter(Boolean).join(' and ') || 'published sources'
  return `The summary, concepts, strengths and criticisms were collated by the site owner from ${from}.`
}

export function theory(t) {
  const note = flag(t)
  const inThemes = ix().theoryThemes.get(t.id) || []
  const inSkills = ix().theorySkills.get(t.id) || []
  const siblings = R().theories.filter((x) => x.family === t.family && x !== t)
  const concepts = (t.concepts || '')
    .split(/;\s*/)
    .map((c) => c.trim())
    .filter(Boolean)
  const part = (h, body) => (body ? `<h2>${h}</h2>${body}` : '')
  return {
    title: t.name,
    html: `${head(
      `<a href="#research">Research</a> · <a href="#research--theories">Career theories</a> · ${esc(familyName(t))}`,
      t.name,
      `<p class="lede">${esc(t.theorists)}${t.category ? ` · ${esc(t.category)}` : ''}</p>${note ? `<p class="r-flag">${esc(note)}</p>` : ''}`,
    )}
<section class="band-x prose r-theory">
${part('Summary', t.summary ? `<p>${esc(t.summary)}</p>` : '')}
${part('Key concepts', concepts.length ? `<ul class="r-tags">${concepts.map((c) => `<li>${esc(c)}</li>`).join('')}</ul>` : '')}
${part('Strengths', t.strengths ? `<p>${esc(t.strengths)}</p>` : '')}
${part('Criticisms and limitations', t.criticisms ? `<p>${esc(t.criticisms)}</p>` : '')}
${part('Key reference', t.ref ? `<p class="r-cite">${esc(t.ref)}</p>` : '')}
${part('Links', t.links?.length ? `<ul class="plain">${t.links.map((l) => `<li>${ext(l.url, esc(l.label || l.url))}</li>`).join('')}</ul>` : '')}
<p class="site-note">${sourceNote(t)} They are not WEF text.</p>
</section>
${
  inThemes.length || inSkills.length
    ? `<section class="band-x tint"><h2>Where it connects with the report</h2>
${inThemes.length ? `<ol class="r-list">${inThemes.map((x) => `<li><h3>${themeLink(x.theme)}</h3><p>${esc(x.why)}</p></li>`).join('')}</ol>` : ''}
${inSkills.length ? `<h3 class="r-sub">Skills in the report</h3><ol class="r-list">${inSkills.map((x) => `<li><h3>${entLink(D.ent.get(x.skill))} <span class="muted">· ${esc(x.concept)}</span></h3><p>${esc(x.why)}</p></li>`).join('')}</ol>` : ''}
<p class="site-note">These links are the site’s reading, not WEF text.</p></section>`
    : `<section class="band-x"><p class="muted">This theory is not yet linked to a theme of the report.</p></section>`
}
${siblings.length ? `<section class="band-x"><h2>Other theories in ${esc(familyName(t))}</h2><ul class="cols">${siblings.map((x) => `<li>${theoryLink(x)}</li>`).join('')}</ul></section>` : ''}`,
  }
}

// ---------- catalogues ----------
const filterBox = (label, ph) => `<p class="rowfilter"><label for="rfilter">${esc(label)}</label><input id="rfilter" type="search" placeholder="${esc(ph)}" spellcheck="false"></p>`
const showChips = (all, linked) =>
  `<div class="chips filters" role="group" aria-label="Show"><button type="button" class="on" data-show="all">All <span class="count">${all}</span></button><button type="button" data-show="linked">Linked to the report <span class="count">${linked}</span></button></div>`

function wireCatalogue(root) {
  const box = root.querySelector('#rfilter')
  let only = false
  const apply = () => {
    const q = box.value.trim().toLowerCase()
    for (const g of root.querySelectorAll('.r-group')) {
      let any = false
      for (const li of g.querySelectorAll('li[data-q]')) {
        li.hidden = (q && !li.dataset.q.includes(q)) || (only && li.dataset.linked !== '1')
        if (!li.hidden) any = true
      }
      g.hidden = !any
    }
    const n = root.querySelectorAll('li[data-q]:not([hidden])').length
    root.querySelector('#rcount').textContent = n === root.querySelectorAll('li[data-q]').length ? '' : `${n} shown`
  }
  box.addEventListener('input', apply)
  root.querySelector('.filters').addEventListener('click', (e) => {
    const b = e.target.closest('button')
    if (!b) return
    for (const x of root.querySelectorAll('.filters button')) x.classList.toggle('on', x === b)
    only = b.dataset.show === 'linked'
    apply()
  })
}

export function theories() {
  const { theories: all, families } = R()
  const linked = all.filter((t) => isLinked(t.id))
  const groups = Object.entries(families)
    .map(([k, name]) => {
      const ts = all.filter((t) => String(t.family) === k)
      if (!ts.length) return ''
      return `<section class="r-group"><h2>${esc(name)} <span class="count">${ts.length}</span></h2><ul class="r-cat">${ts
        .map((t) => {
          const n = (ix().theoryThemes.get(t.id) || []).length
          const q = [t.name, t.theorists, t.concepts, t.category].filter(Boolean).join(' ').toLowerCase()
          return `<li data-q="${esc(q)}" data-linked="${isLinked(t.id) ? 1 : 0}"><span>${theoryLink(t)}${unchecked(t)}<span class="r-meta"> · ${esc(t.theorists)}</span></span>${n ? `<span class="muted">${n} ${n === 1 ? 'theme' : 'themes'}</span>` : ''}</li>`
        })
        .join('')}</ul></section>`
    })
    .join('')
  return {
    title: 'Career theories',
    html: `${head(
      '<a href="#research">Research</a>',
      'Career theories',
      `<p class="lede">${all.length} career theories and models in ${Object.keys(families).length} families. Their summaries and notes were collated by the site owner from the sources listed on each theory’s page, starting from the MARCR list of career theories. ${linked.length} are linked to themes or skills in the report.</p>
${filterBox('Filter', 'Name, theorist or concept')}${showChips(all.length, linked.length)}<p class="r-meta" id="rcount" aria-live="polite"></p>`,
    )}
<div class="band-x results r-catalogue">${groups}</div>`,
    after: wireCatalogue,
  }
}

export function papers(hl) {
  const { papers: all, collections } = R()
  const linked = all.filter((p) => ix().paperThemes.has(p.id))
  const groups = Object.entries(collections)
    .map(([k, name]) => {
      const ps = all.filter((p) => p.coll === k)
      if (!ps.length) return ''
      return `<section class="r-group"><h2>${esc(name)} <span class="count">${ps.length}</span></h2><ol class="r-list r-papers">${ps
        .map((p) => {
          const th = ix().paperThemes.get(p.id) || []
          const q = [p.who, p.year, p.title, p.where].filter(Boolean).join(' ').toLowerCase()
          return `<li id="paper-${esc(p.id)}" data-q="${esc(q)}" data-linked="${th.length ? 1 : 0}"${p.id === hl ? ' class="hl"' : ''}><p class="r-cite">${cite(p)}</p>${th.length ? `<p class="r-meta">Linked to ${th.map((x) => themeLink(x.theme)).join(', ')}</p>` : ''}</li>`
        })
        .join('')}</ol></section>`
    })
    .join('')
  return {
    title: 'Papers and reports',
    html: `${head(
      '<a href="#research">Research</a>',
      'Papers and reports',
      `<p class="lede">${all.length} papers, reports and articles on career guidance, AI and work, labour-market data and education, from the site owner’s library. ${linked.length} are linked to themes in the report.</p>
${filterBox('Filter', 'Author, title or year')}${showChips(all.length, linked.length)}<p class="r-meta" id="rcount" aria-live="polite"></p>
<p class="site-note">Titles link to the publisher, journal or author’s page where one is known. Some may need a subscription.</p>`,
    )}
<div class="band-x results r-catalogue">${groups}</div>`,
    after: (root) => {
      wireCatalogue(root)
      const el = hl && root.querySelector(`#paper-${CSS.escape(hl)}`)
      if (el) requestAnimationFrame(() => el.scrollIntoView({ block: 'center' }))
    },
  }
}

// ---------- links from report pages ----------
// A short editorial section for skill, trend and other entity pages the research cross-references.
export function researchFor(e) {
  if (!D.R) return ''
  const sk = R().skills.find((s) => s.skill === e.id)
  const themes = ix().entThemes.get(e.id) || []
  if (!sk && !themes.length) return ''
  return `<section class="band-x"><h2>Career theory and research</h2>
${sk ? `<h3 class="r-sub">Related ideas in career theory</h3><ol class="r-list">${sk.links.map((l) => `<li><h3>${theoryLink(D.theory.get(l.theory))} <span class="muted">· ${esc(l.concept)}</span></h3><p>${esc(l.why)}</p></li>`).join('')}</ol>` : ''}
${themes.length ? `<h3 class="r-sub">Research themes</h3><ul class="plain r-themes">${themes.map((t) => `<li>${themeLink(t)} <span class="muted">${t.theories.length} theories · ${t.papers.length} papers</span></li>`).join('')}</ul>` : ''}
<p class="site-note">These links are the site’s reading of where career theory and other research connect with the report. They are not WEF text. <a href="#research">About the Research section</a></p></section>`
}

// Themes that cite a figure, for the figure page.
export function themesOfFigure(f) {
  if (!D.R) return []
  return ix().figThemes.get(f.id) || []
}
