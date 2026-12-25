// Savingwise flagship motion & interactive telemetry. Zero external deps, strict CSP.
(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches
  const finePointer = matchMedia('(pointer: fine)').matches
  const qs = (sel, root = document) => root.querySelector(sel)
  const qsa = (sel, root = document) => Array.from(root.querySelectorAll(sel))

  // ── 1. Scroll Progress Ribbon + Frosted Header + Preview 3D Tilt ──
  const progressBar = qs('.scroll-progress')
  const header = qs('.top')
  const preview = qs('.preview')
  let ticking = false

  function onScroll() {
    if (ticking) return
    ticking = true
    requestAnimationFrame(() => {
      const y = scrollY
      const max = Math.max(1, document.documentElement.scrollHeight - innerHeight)
      if (progressBar) progressBar.style.transform = `scaleX(${Math.min(1, y / max)})`
      if (header) header.classList.toggle('scrolled', y > 20)
      if (preview && !reduced && innerWidth > 760) {
        const rect = preview.getBoundingClientRect()
        const progress = Math.max(0, Math.min(1, (innerHeight - rect.top) / (innerHeight * 0.72)))
        const eased = 1 - Math.pow(1 - progress, 3)
        preview.style.setProperty('--tilt', ((1 - eased) * 7).toFixed(2) + 'deg')
        preview.style.setProperty('--lift', ((1 - eased) * 16).toFixed(1) + 'px')
        preview.style.setProperty('--scale', (0.975 + eased * 0.025).toFixed(4))
      }
      ticking = false
    })
  }
  addEventListener('scroll', onScroll, { passive: true })
  addEventListener('resize', onScroll, { passive: true })
  onScroll()

  // ── 2. Active Navigation Highlighting ─────────────────────────────
  const navLinks = qsa('.top nav a[href^="#"]')
  if (navLinks.length) {
    const sections = navLinks
      .map(link => ({ link, el: qs(link.getAttribute('href')) }))
      .filter(item => item.el)
    if (sections.length && 'IntersectionObserver' in window) {
      const spy = new IntersectionObserver(entries => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue
          const match = sections.find(s => s.el === entry.target)
          if (match) {
            navLinks.forEach(a => a.classList.toggle('active', a === match.link))
          }
        }
      }, { rootMargin: '-25% 0px -60% 0px' })
      sections.forEach(s => spy.observe(s.el))
    }
  }

  // ── 3. Cursor Spotlight on Cards & Surfaces ───────────────────────
  if (finePointer) {
    qsa('.stat, .chart-panel, .budget-card, .final-cta').forEach(el => {
      el.classList.add('spotlight')
      el.addEventListener('pointermove', e => {
        const r = el.getBoundingClientRect()
        el.style.setProperty('--mx', (e.clientX - r.left) + 'px')
        el.style.setProperty('--my', (e.clientY - r.top) + 'px')
      })
    })
  }

  // ── 4. Magnetic Pull on Primary CTAs ──────────────────────────────
  if (finePointer && !reduced) {
    qsa('.action.primary, .action.light').forEach(btn => {
      btn.classList.add('magnetic')
      btn.addEventListener('pointermove', e => {
        const r = btn.getBoundingClientRect()
        const dx = (e.clientX - r.left - r.width / 2) * 0.16
        const dy = (e.clientY - r.top - r.height / 2) * 0.22
        btn.style.transform = `translate3d(${dx.toFixed(1)}px, ${(dy - 2).toFixed(1)}px, 0)`
      })
      btn.addEventListener('pointerleave', () => {
        btn.style.transform = ''
      })
    })
  }

  // ── 5. Micro Spark Burst Helper ───────────────────────────────────
  function sparkBurst(x, y, colors = ['#b19afa', '#49e2b0', '#ff82bd', '#ffaf61']) {
    if (reduced) return
    for (let i = 0; i < 14; i++) {
      const dot = document.createElement('span')
      dot.className = 'spark-burst'
      const angle = (Math.PI * 2 * i) / 14 + (Math.random() - 0.5) * 0.35
      const dist = 34 + Math.random() * 52
      dot.style.left = x + 'px'
      dot.style.top = y + 'px'
      dot.style.background = colors[i % colors.length]
      dot.style.setProperty('--tx', (Math.cos(angle) * dist).toFixed(1) + 'px')
      dot.style.setProperty('--ty', (Math.sin(angle) * dist).toFixed(1) + 'px')
      document.body.append(dot)
      dot.addEventListener('animationend', () => dot.remove(), { once: true })
    }
  }
  document.addEventListener('click', e => {
    const target = e.target.closest('button.primary, a.action.primary')
    if (target && !target.disabled) {
      const r = target.getBoundingClientRect()
      sparkBurst(r.left + r.width / 2, r.top + r.height / 2)
    }
  })

  // ── 6. Indian Rupee Count-Up Animation ────────────────────────────
  function formatINR(value, hasDecimals) {
    const neg = value < 0
    const abs = Math.abs(value)
    const fixed = hasDecimals ? abs.toFixed(2) : Math.round(abs).toString()
    const [whole, dec] = fixed.split('.')
    const formatted = Number(whole).toLocaleString('en-IN')
    return (neg ? '-₹' : '₹') + formatted + (dec !== undefined ? '.' + dec : '')
  }

  function animateValue(el) {
    const raw = el.textContent.trim()
    const rupeeMatch = raw.match(/^(-?)₹([\d,]+(?:\.\d{1,2})?)$/)
    const pctMatch = raw.match(/^(-?\d+)%$/)
    if (!rupeeMatch && !pctMatch) return
    const target = rupeeMatch
      ? (rupeeMatch[1] ? -1 : 1) * parseFloat(rupeeMatch[2].replace(/,/g, ''))
      : parseInt(pctMatch[1], 10)
    const hasDecimals = Boolean(rupeeMatch && rupeeMatch[2].includes('.'))
    if (isNaN(target) || target === 0) return
    const duration = 900
    const start = performance.now()
    const step = now => {
      const t = Math.min(1, (now - start) / duration)
      const eased = 1 - Math.pow(1 - t, 3)
      const current = target * eased
      el.textContent = rupeeMatch ? formatINR(current, hasDecimals) : Math.round(current) + '%'
      if (t < 1) requestAnimationFrame(step)
      else el.textContent = raw
    }
    requestAnimationFrame(step)
  }

  if (!reduced && 'IntersectionObserver' in window) {
    const countObserver = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue
        animateValue(entry.target)
        countObserver.unobserve(entry.target)
      }
    }, { threshold: 0.3 })
    qsa('.stat strong, .donut-center strong').forEach(el => countObserver.observe(el))
  }

  // ── 7. Sliding Pill Indicator on .tabs ────────────────────────────
  function initTabPills() {
    qsa('.tabs').forEach(group => {
      const buttons = qsa('button', group)
      if (!buttons.length) return
      const pill = document.createElement('span')
      pill.className = 'tab-pill'
      pill.setAttribute('aria-hidden', 'true')
      group.classList.add('has-pill')
      group.prepend(pill)

      const move = () => {
        const active = group.querySelector('button[aria-pressed=true]') || buttons[0]
        if (!active || active.offsetWidth === 0) {
          pill.style.opacity = '0'
          return
        }
        pill.style.opacity = '1'
        pill.style.width = active.offsetWidth + 'px'
        pill.style.transform = `translateX(${active.offsetLeft}px)`
      }
      move()
      buttons.forEach(btn => btn.addEventListener('click', () => requestAnimationFrame(move)))
      addEventListener('resize', move, { passive: true })
      // Observe attribute changes for external tab toggles
      const mo = new MutationObserver(move)
      buttons.forEach(btn => mo.observe(btn, { attributes: true, attributeFilter: ['aria-pressed'] }))
    })
  }
  initTabPills()

  // ── 8. Interactive Cash Flow Chart Crosshair + Floating Tooltip ───
  function parseINR(text) {
    const m = text.match(/(-?)₹([\d,]+(?:\.\d{1,2})?)/)
    if (!m) return 0
    return (m[1] ? -1 : 1) * parseFloat(m[2].replace(/,/g, ''))
  }

  qsa('[data-plot]').forEach(container => {
    const svg = qs('svg.chart', container)
    if (!svg) return
    const circles = qsa('circle', svg)
    const half = circles.length / 2
    if (half < 2 || circles.length % 2 !== 0) return

    const points = []
    for (let i = 0; i < half; i++) {
      const incEl = circles[i]
      const expEl = circles[i + half]
      const incText = qs('title', incEl)?.textContent || ''
      const expText = qs('title', expEl)?.textContent || ''
      const month = incText.split(' ')[0] || ''
      const incVal = parseINR(incText)
      const expVal = parseINR(expText)
      points.push({
        month,
        x: parseFloat(incEl.getAttribute('cx')),
        incY: parseFloat(incEl.getAttribute('cy')),
        expY: parseFloat(expEl.getAttribute('cy')),
        incText: incText.replace(month, '').trim(),
        expText: expText.replace(month, '').trim(),
        netVal: incVal - expVal,
      })
    }

    const ns = 'http://www.w3.org/2000/svg'
    const line = document.createElementNS(ns, 'line')
    line.setAttribute('class', 'crosshair-line')
    line.setAttribute('y1', '14')
    line.setAttribute('y2', '156')
    const dotInc = document.createElementNS(ns, 'circle')
    dotInc.setAttribute('class', 'focus-dot')
    dotInc.setAttribute('r', '5.5')
    dotInc.setAttribute('fill', '#49e2b0')
    dotInc.setAttribute('stroke', '#0e0a20')
    dotInc.setAttribute('stroke-width', '2.5')
    dotInc.style.color = '#49e2b0'
    const dotExp = document.createElementNS(ns, 'circle')
    dotExp.setAttribute('class', 'focus-dot')
    dotExp.setAttribute('r', '5.5')
    dotExp.setAttribute('fill', '#ff799c')
    dotExp.setAttribute('stroke', '#0e0a20')
    dotExp.setAttribute('stroke-width', '2.5')
    dotExp.style.color = '#ff799c'
    svg.append(line, dotInc, dotExp)

    const wrap = document.createElement('div')
    wrap.className = 'plot-wrap'
    svg.parentNode.insertBefore(wrap, svg)
    wrap.append(svg)

    const tip = document.createElement('div')
    tip.className = 'chart-tooltip'
    wrap.append(tip)

    function show(idx) {
      const p = points[idx]
      line.setAttribute('x1', p.x)
      line.setAttribute('x2', p.x)
      dotInc.setAttribute('cx', p.x)
      dotInc.setAttribute('cy', p.incY)
      dotExp.setAttribute('cx', p.x)
      dotExp.setAttribute('cy', p.expY)
      line.classList.add('visible')
      dotInc.classList.add('visible')
      dotExp.classList.add('visible')

      const netStr = (p.netVal >= 0 ? '+' : '') + formatINR(p.netVal, Math.abs(p.netVal % 1) > 0.001)
      const netCls = p.netVal >= 0 ? 'tt-pos' : 'tt-neg'
      tip.innerHTML = ''
      const m = document.createElement('div')
      m.className = 'tt-month'
      m.textContent = p.month
      const r1 = document.createElement('div')
      r1.className = 'tt-row'
      r1.innerHTML = '<span class="tt-label"><i class="tt-dot" style="background:#49e2b0"></i>Income</span><strong></strong>'
      r1.querySelector('strong').textContent = p.incText
      const r2 = document.createElement('div')
      r2.className = 'tt-row'
      r2.innerHTML = '<span class="tt-label"><i class="tt-dot" style="background:#ff799c"></i>Expenses</span><strong></strong>'
      r2.querySelector('strong').textContent = p.expText
      const r3 = document.createElement('div')
      r3.className = 'tt-row tt-net'
      const r3l = document.createElement('span')
      r3l.className = 'tt-label'
      r3l.textContent = 'Net'
      const r3v = document.createElement('strong')
      r3v.className = netCls
      r3v.textContent = netStr
      r3.append(r3l, r3v)
      tip.append(m, r1, r2, r3)

      const pct = (p.x / 510) * 100
      tip.style.left = Math.max(18, Math.min(82, pct)) + '%'
      tip.classList.add('visible')
    }

    function hide() {
      line.classList.remove('visible')
      dotInc.classList.remove('visible')
      dotExp.classList.remove('visible')
      tip.classList.remove('visible')
    }

    wrap.addEventListener('pointermove', e => {
      const r = svg.getBoundingClientRect()
      if (!r.width) return
      const svgX = ((e.clientX - r.left) / r.width) * 510
      let nearest = 0
      let best = Infinity
      points.forEach((p, i) => {
        const d = Math.abs(p.x - svgX)
        if (d < best) { best = d; nearest = i }
      })
      show(nearest)
    })
    wrap.addEventListener('pointerleave', hide)
  })

  // ── 9. Interactive Donut ↔ Category Legend Cross-Highlight ────────
  qsa('.distribution').forEach(dist => {
    const donut = qs('.donut', dist)
    const center = qs('.donut-center', dist)
    const slices = qsa('.ring circle', dist)
    const legendRows = qsa('.categories .row', dist)
    if (!donut || !center || !slices.length || slices.length !== legendRows.length) return

    const originalHTML = center.innerHTML
    const totals = slices.map(s => parseINR(qs('title', s)?.textContent || ''))
    const sum = totals.reduce((a, b) => a + b, 0) || 1

    function highlight(idx) {
      donut.classList.add('dimming')
      qs('.categories', dist)?.classList.add('dimming')
      slices.forEach((s, i) => s.classList.toggle('active', i === idx))
      legendRows.forEach((r, i) => r.classList.toggle('active', i === idx))
      const raw = qs('title', slices[idx])?.textContent || ''
      const [name, amount] = raw.split(' · ')
      const pct = Math.round((totals[idx] / sum) * 100)
      center.innerHTML = ''
      const strong = document.createElement('strong')
      strong.textContent = pct + '%'
      const span = document.createElement('span')
      span.textContent = name || ''
      if (amount) {
        const amt = document.createElement('b')
        amt.textContent = amount
        span.append(amt)
      }
      center.append(strong, span)
      center.classList.add('pop')
    }

    function reset() {
      donut.classList.remove('dimming')
      qs('.categories', dist)?.classList.remove('dimming')
      slices.forEach(s => s.classList.remove('active'))
      legendRows.forEach(r => r.classList.remove('active'))
      center.innerHTML = originalHTML
      center.classList.remove('pop')
    }

    slices.forEach((s, i) => {
      s.addEventListener('pointerenter', () => highlight(i))
      s.addEventListener('pointerleave', reset)
    })
    legendRows.forEach((r, i) => {
      r.addEventListener('pointerenter', () => highlight(i))
      r.addEventListener('pointerleave', reset)
    })
  })

  // ── 10. Animated Budget Progress Bars + Stagger Grid ──────────────
  const budgetsSection = qs('#budgets')
  const budgetGrid = qs('.budget-grid')
  if (budgetGrid) {
    budgetGrid.classList.add('stagger')
    qsa('.budget-card', budgetGrid).forEach((card, i) => card.style.setProperty('--i', i))
  }
  const howList = qs('#how-it-works ol')
  if (howList) {
    howList.classList.add('stagger')
    qsa('li', howList).forEach((li, i) => li.style.setProperty('--i', i))
  }
  if (budgetsSection && !reduced && 'IntersectionObserver' in window) {
    budgetsSection.classList.add('animate-bars')
    const bo = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue
        requestAnimationFrame(() => budgetsSection.classList.remove('animate-bars'))
        budgetGrid?.classList.add('shown')
        bo.unobserve(budgetsSection)
      }
    }, { threshold: 0.15 })
    bo.observe(budgetsSection)
  } else {
    budgetGrid?.classList.add('shown')
  }

  if ('IntersectionObserver' in window) {
    const so = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue
        entry.target.classList.add('shown')
        so.unobserve(entry.target)
      }
    }, { threshold: 0.15 })
    qsa('.stagger').forEach(el => so.observe(el))
  } else {
    qsa('.stagger').forEach(el => el.classList.add('shown'))
  }

  // ── 11. ⌘K / Ctrl+K Command Palette (Dashboard & Demo) ────────────
  const isDashboard = Boolean(qs('.dashboard'))
  if (isDashboard) {
    const palette = document.createElement('dialog')
    palette.className = 'cmd-palette'
    palette.setAttribute('aria-label', 'Quick commands')
    palette.innerHTML =
      '<div class="cmd-head">' +
        '<span class="cmd-glyph" aria-hidden="true">⌘</span>' +
        '<input type="search" placeholder="Type a command or jump to…" aria-label="Search commands" autocomplete="off">' +
        '<kbd>Esc</kbd>' +
      '</div>' +
      '<div class="cmd-list" role="listbox"></div>' +
      '<div class="cmd-foot"><span>↑↓ Navigate</span><span>↵ Run</span><span>⌘K Toggle</span></div>'
    document.body.append(palette)

    const actions = [
      { label: 'Add transaction', hint: 'Action', run: () => qs('#add')?.click() },
      ...(qs('#add-budget') ? [{ label: 'Set monthly budget', hint: 'Action', run: () => qs('#add-budget')?.click() }] : []),
      { label: 'Jump to Overview', hint: 'Section', run: () => { location.hash = '#overview' } },
      { label: 'Jump to Monthly budgets', hint: 'Section', run: () => { location.hash = '#budgets' } },
      { label: 'Jump to Transactions', hint: 'Section', run: () => { location.hash = '#transactions' } },
      { label: 'Show 3M cash flow', hint: 'Chart', run: () => qs('[data-months="3"]')?.click() },
      { label: 'Show 6M cash flow', hint: 'Chart', run: () => qs('[data-months="6"]')?.click() },
      { label: 'Show 12M cash flow', hint: 'Chart', run: () => qs('[data-months="12"]')?.click() },
      { label: 'Filter: Expenses only', hint: 'Filter', run: () => { qs('[data-filter="expense"]')?.click(); location.hash = '#transactions' } },
      { label: 'Filter: Income only', hint: 'Filter', run: () => { qs('[data-filter="income"]')?.click(); location.hash = '#transactions' } },
      { label: 'Filter: All transactions', hint: 'Filter', run: () => { qs('[data-filter="all"]')?.click(); location.hash = '#transactions' } },
      { label: 'Export CSV', hint: 'Download', run: () => qs('#state button[value="csv"]')?.click() },
    ]

    const input = qs('input', palette)
    const list = qs('.cmd-list', palette)
    let visible = actions.slice()
    let activeIdx = 0

    function render() {
      const q = input.value.trim().toLowerCase()
      visible = actions.filter(a => a.label.toLowerCase().includes(q) || a.hint.toLowerCase().includes(q))
      activeIdx = Math.min(activeIdx, Math.max(0, visible.length - 1))
      list.innerHTML = ''
      if (!visible.length) {
        const empty = document.createElement('div')
        empty.className = 'cmd-empty'
        empty.textContent = 'No matching commands.'
        list.append(empty)
        return
      }
      visible.forEach((a, i) => {
        const btn = document.createElement('button')
        btn.type = 'button'
        btn.className = 'cmd-item'
        btn.setAttribute('role', 'option')
        btn.setAttribute('aria-selected', String(i === activeIdx))
        const name = document.createElement('span')
        name.textContent = a.label
        const hint = document.createElement('small')
        hint.textContent = a.hint
        btn.append(name, hint)
        btn.addEventListener('pointerenter', () => {
          activeIdx = i
          qsa('.cmd-item', list).forEach((el, j) => el.setAttribute('aria-selected', String(j === i)))
        })
        btn.addEventListener('click', () => {
          palette.close()
          a.run()
        })
        list.append(btn)
      })
    }

    function openPalette() {
      if (palette.open) { palette.close(); return }
      input.value = ''
      activeIdx = 0
      render()
      palette.showModal()
      input.focus()
    }

    const trigger = qs('.cmd-trigger')
    if (trigger) trigger.addEventListener('click', openPalette)
    palette.addEventListener('click', e => {
      if (e.target === palette) palette.close()
    })
    input.addEventListener('input', () => { activeIdx = 0; render() })
    input.addEventListener('keydown', e => {
      if (e.key === 'ArrowDown') {
        e.preventDefault()
        activeIdx = Math.min(visible.length - 1, activeIdx + 1)
        render()
      } else if (e.key === 'ArrowUp') {
        e.preventDefault()
        activeIdx = Math.max(0, activeIdx - 1)
        render()
      } else if (e.key === 'Enter' && visible[activeIdx]) {
        e.preventDefault()
        const cmd = visible[activeIdx]
        palette.close()
        cmd.run()
      }
    })
    document.addEventListener('keydown', e => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        openPalette()
      }
    })
  }
})()
