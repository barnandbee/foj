import './fonts.js'
import './style.css'
import { D, TYPES, chapters, entHash, hashEnt, load } from './data.js'
import { mount } from './charts.js'
import { attachDropdown, buildIndex, hashQuery } from './search.js'
import { browse, chaptersIndex, figurePage, home, method, notFound, profile, reader, searchPage } from './views.js'
import { compare, economies, rank } from './part2.js'
import { papers, research, theme, theories, theory } from './research.js'
import { gate, hasLogin, signOut, unlocked } from './gate.js'

const main = document.getElementById('main')
const tipEl = document.getElementById('tip')
let pendingHl = null

// ---------- routing: plain #name hashes so links work on any static host ----------
function route() {
  const h = decodeURIComponent(location.hash.slice(1))
  if (!h) return home()
  if (h === 'search' || h.startsWith('search-')) return searchPage(hashQuery(h))
  if (['jobs', 'skills', 'trends', 'industries', 'regions'].includes(h)) return browse(h)
  if (h === 'economies') return economies()
  if (h === 'compare' || h.startsWith('compare--')) return compare(h.split('--').slice(1).map((x) => hashEnt(x)?.id).filter(Boolean))
  if (h === 'rank' || h.startsWith('rank--')) {
    const [, key, type] = h.split('--')
    return rank(key, type)
  }
  if (h === 'chapters' || h === 'report') return chaptersIndex()
  if (h === 'method') return method()
  if (h === 'research') return research()
  if (h.startsWith('research--')) {
    const [, a, b] = h.split('--')
    if (a === 'theories') return theories()
    if (a === 'papers') return papers(b && D.paper.has(b) ? b : null)
    if (D.theme.has(a)) return theme(D.theme.get(a))
  }
  if (h.startsWith('theory-') && D.theory.has(h.slice(7))) return theory(D.theory.get(h.slice(7)))
  if (D.fig.has(h)) {
    const hl = pendingHl
    pendingHl = null
    return figurePage(D.fig.get(h), hl)
  }
  const ch = chapters().find((c) => c.key === h)
  if (ch) return reader(ch)
  const pm = /^p(\d+)-(\d+)$/.exec(h)
  if (pm && D.pas.has(h)) {
    const p = D.pas.get(h)
    const c = chapters().find((x) => x.title === p.chapter || String(x.num) === String(p.chapter))
    if (c) return reader(c, h)
  }
  const e = hashEnt(h)
  if (e && TYPES[e.type]) {
    if (entHash(e.id) !== h) history.replaceState(null, '', '#' + entHash(e.id))
    return profile(e)
  }
  return notFound(h)
}

function render() {
  hideTip()
  const view = route()
  document.title = view.title ? `${view.title} · Work Futures Explorer` : 'Work Futures Explorer'
  main.innerHTML = view.html
  const cur = location.hash.slice(1)
  for (const a of document.querySelectorAll('.nav a')) {
    const target = a.getAttribute('href').slice(1)
    a.toggleAttribute('aria-current', cur === target || (target === 'research' && /^(research--|theory-)/.test(cur)))
  }
  document.body.classList.toggle('is-home', !location.hash.slice(1))
  wire(main)
  view.after?.(main)
  if (!/^p\d+-\d+$/.test(location.hash.slice(1))) window.scrollTo(0, 0)
  main.focus({ preventScroll: true })
}

function wire(root) {
  // Stacked tables on phones label each cell with its column heading.
  for (const td of root.querySelectorAll('.stack td')) {
    const t = td.closest('table')
    let i = 0
    let p = td
    while ((p = p.previousElementSibling)) i += p.colSpan
    td.dataset.l = t.tHead?.rows[0]?.cells[i]?.textContent || ''
  }
  mount(root)
  fitLabels(root)
  const hs = root.querySelector('#homesearch, #pagesearch')
  if (hs) {
    const input = hs.querySelector('input')
    attachDropdown(input, hs.querySelector('.dd'))
    if (hs.id === 'homesearch' && matchMedia('(pointer: fine)').matches) input.focus({ preventScroll: true })
  }
  for (const box of root.querySelectorAll('.rf')) {
    box.addEventListener('input', () => {
      const q = box.value.trim().toLowerCase()
      const chart = box.closest('.chart')
      for (const r of chart.querySelectorAll('[data-label]')) r.hidden = q && !r.dataset.label.toLowerCase().includes(q)
      for (const g of chart.querySelectorAll('.grp')) {
        let n = g.nextElementSibling
        let any = false
        while (n && !n.classList.contains('grp') && !n.classList.contains('axis')) {
          if (!n.hidden) any = true
          n = n.nextElementSibling
        }
        g.hidden = !any
      }
    })
  }
}

// Labels inside stacked segments show only where they fit.
function fitLabels(root) {
  for (const s of root.querySelectorAll('.seg > span')) {
    s.parentElement.classList.remove('nolab')
    if (s.scrollWidth > s.parentElement.clientWidth - 6) s.parentElement.classList.add('nolab')
  }
}
const ro = new ResizeObserver(() => fitLabels(main))
ro.observe(main)

// ---------- tooltip ----------
function showTip(el, x, y) {
  const lines = el.dataset.tip.split('\n')
  tipEl.replaceChildren()
  lines.forEach((l, i) => {
    const d = document.createElement('div')
    d.textContent = l
    d.className = i === 0 ? 'tip-v' : i === 1 ? 'tip-l' : 'tip-n'
    tipEl.append(d)
  })
  tipEl.hidden = false
  const r = tipEl.getBoundingClientRect()
  let left = x + 14
  let top = y + 14
  if (left + r.width > innerWidth - 8) left = Math.max(8, x - r.width - 14)
  if (top + r.height > innerHeight - 8) top = Math.max(8, y - r.height - 14)
  tipEl.style.transform = `translate(${Math.round(left)}px,${Math.round(top)}px)`
}
function hideTip() {
  tipEl.hidden = true
}
document.addEventListener('pointermove', (e) => {
  const el = e.target.closest?.('[data-tip]')
  if (el && el.dataset.tip) showTip(el, e.clientX, e.clientY)
  else hideTip()
})
document.addEventListener('focusin', (e) => {
  const el = e.target.closest?.('[data-tip]')
  if (el && el.dataset.tip) {
    const r = el.getBoundingClientRect()
    showTip(el, r.left, r.bottom)
  } else hideTip()
})
document.addEventListener('scroll', hideTip, { passive: true })
document.addEventListener('click', (e) => {
  const g = e.target.closest?.('[data-href]')
  if (g) location.hash = g.dataset.href
  const a = e.target.closest?.('a[href^="#fig-"], a[href^="#tab-"]')
  if (a) {
    const ctx = a.closest('.ctx')
    const prof = location.hash.slice(1)
    const ent = hashEnt(prof)
    pendingHl = ctx && ent ? ent.id : null
  }
})
document.addEventListener('keydown', (e) => {
  if (e.key === '/' && !/input|textarea/i.test(document.activeElement?.tagName)) {
    const q = document.getElementById('q-home') || document.getElementById('q-top')
    q?.focus()
    e.preventDefault()
  }
  if (e.key === 'Escape') hideTip()
})

// ---------- boot ----------
async function boot() {
  if (!unlocked()) {
    await gate(main)
    main.innerHTML = '<p class="loading band-x" id="loading">Loading report data…</p>'
  }
  const out = document.getElementById('signout')
  if (hasLogin && out) {
    out.hidden = false
    out.addEventListener('click', signOut)
  }
  const loading = document.getElementById('loading')
  try {
    await load((bytes) => (loading.textContent = `Loading report data… ${(bytes / 1048576).toFixed(1)} MB`))
  } catch (err) {
    loading.textContent = `The data could not be loaded (${err.message}). Reload the page to try again.`
    return
  }
  buildIndex()
  attachDropdown(document.getElementById('q-top'), document.getElementById('dd-top'))
  addEventListener('hashchange', render)
  render()
}
boot()
