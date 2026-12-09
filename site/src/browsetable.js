// Sort and filter for the browse tables (#btable with #bfilter).
export function wireBrowse(root) {
  const table = root.querySelector('#btable')
  const tbody = table.tBodies[0]
  let dir = 1
  let key = 'name'
  table.tHead.addEventListener('click', (e) => {
    const th = e.target.closest('th[data-sort]')
    if (!th || e.target.closest('a')) return
    const k = th.dataset.sort
    dir = k === key ? -dir : k === 'name' || k === 'group' ? 1 : -1
    key = k
    const rows = [...tbody.rows]
    const get = (r) => r.dataset[k]
    rows.sort((a, b) => {
      const x = get(a)
      const y = get(b)
      if (k === 'name' || k === 'group') return dir * x.localeCompare(y) || a.dataset.name.localeCompare(b.dataset.name)
      if (x === '' && y === '') return 0
      if (x === '') return 1
      if (y === '') return -1
      return dir * (+x - +y)
    })
    tbody.append(...rows)
    for (const h of table.tHead.querySelectorAll('th')) h.removeAttribute('aria-sort')
    th.setAttribute('aria-sort', dir > 0 ? 'ascending' : 'descending')
  })
  root.querySelector('#bfilter').addEventListener('input', (e) => {
    const q = e.target.value.trim().toLowerCase()
    for (const r of tbody.rows) r.hidden = q && !r.dataset.name.includes(q) && !r.dataset.group.toLowerCase().includes(q)
  })
}
