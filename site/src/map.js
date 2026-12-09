// World map of the 55 economy profiles, coloured by one metric. Country shapes: Natural Earth
// 1:110m via world-atlas, loaded only when a map is shown.
import { geoEqualEarth, geoPath } from 'd3-geo'
import { feature } from 'topojson-client'
import { esc, num, tip, valText, srcNote } from './fmt.js'

let world = null
async function loadWorld() {
  if (!world) {
    const topo = (await import('world-atlas/countries-110m.json')).default
    world = feature(topo, topo.objects.countries).features.filter((f) => f.id !== '010') // no Antarctica
  }
  return world
}

// Profile names that differ from the Natural Earth names
const NE_NAME = { Türkiye: 'Turkey' }
// Economies too small for the 1:110m shapes, drawn as dots (longitude, latitude)
const DOTS = { Bahrain: [50.55, 26.07], 'Hong Kong SAR, China': [114.17, 22.32], Singapore: [103.82, 1.35] }

export function colourScale(values, diverging) {
  const xs = values.filter((x) => typeof x === 'number')
  const min = Math.min(...xs)
  const max = Math.max(...xs)
  if (diverging) {
    const m = Math.max(Math.abs(min), Math.abs(max)) || 1
    return {
      min: -m,
      max: m,
      grad: 'linear-gradient(90deg,var(--neg),var(--midfill),var(--pos))',
      of: (x) => (x >= 0 ? `color-mix(in oklab, var(--pos) ${Math.round((x / m) * 100)}%, var(--midfill))` : `color-mix(in oklab, var(--neg) ${Math.round((-x / m) * 100)}%, var(--midfill))`),
    }
  }
  const span = max - min || 1
  return {
    min,
    max,
    grad: 'linear-gradient(90deg,var(--seq-lo),var(--seq-hi))',
    of: (x) => `color-mix(in oklab, var(--seq-hi) ${Math.round(((x - min) / span) * 100)}%, var(--seq-lo))`,
  }
}

export function mapLegend(scale, unit, label) {
  const u = unit === '%' ? '%' : ''
  const f = (x) => esc(num(+x.toFixed(1))) + u
  return `<div class="scale map-scale"><div class="ramp-w"><span class="ramp" style="background:${scale.grad}"></span><span class="stops"><span>${f(scale.min)}</span><span>${f(scale.max)}</span></span></div><span class="scale-u">${esc(label)}</span><span class="map-na"><i></i>No profile or no value</span></div>`
}

// items: [{ name, href, rec, label }] for economies with a value. Draws into el and redraws on resize.
export async function drawMap(el, items, scale, unit) {
  const feats = await loadWorld()
  const byName = new Map(items.map((it) => [NE_NAME[it.name] || it.name, it]))
  let lastW = 0
  const draw = () => {
    const W = Math.round(el.clientWidth)
    if (!W || W === lastW) return
    lastW = W
    const H = Math.round(W * 0.47)
    const proj = geoEqualEarth().fitExtent([[2, 2], [W - 2, H - 2]], { type: 'FeatureCollection', features: feats })
    const path = geoPath(proj)
    let s = ''
    for (const f of feats) {
      const it = byName.get(f.properties.name)
      if (it) {
        s += `<path class="cty on" d="${path(f)}" style="fill:${scale.of(it.rec.v)}" data-href="${esc(it.href)}" data-tip="${tip(valText(it.rec, unit), `${it.name}: ${it.label}`, srcNote(it.rec))}"></path>`
      } else s += `<path class="cty" d="${path(f)}"></path>`
    }
    for (const it of items) {
      const ll = DOTS[it.name]
      if (!ll) continue
      const [x, y] = proj(ll)
      s += `<circle class="cty on dotc" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${W < 500 ? 3.5 : 5}" style="fill:${scale.of(it.rec.v)}" data-href="${esc(it.href)}" data-tip="${tip(valText(it.rec, unit), `${it.name}: ${it.label}`, srcNote(it.rec))}"></circle>`
    }
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="World map of ${items.length} economies; the ranked list below gives every value">${s}</svg>`
  }
  new ResizeObserver(draw).observe(el)
  draw()
}

export const MAP_CREDIT = 'Map: Natural Earth 1:110m country outlines (public domain), via world-atlas. Bahrain, Hong Kong SAR and Singapore are drawn as dots because the outlines leave them out.'
