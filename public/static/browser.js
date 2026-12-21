// Browser-only interactions and compatibility with previously shared links.
function anchors() {
  const hash = location.hash.slice(1)
  if (location.pathname === '/' && ['login', 'signup', 'demo'].includes(hash)) {
    location.replace('/' + hash)
  }
  document.querySelector('#navigation')?.classList.remove('open')
  document.querySelector('.menu')?.setAttribute('aria-expanded', 'false')
}
anchors()
window.addEventListener('hashchange', anchors)
window.addEventListener('pageshow', e => { if (e.persisted) location.reload() })
document.addEventListener('keydown', e => { if (e.key === 'Escape') anchors() })
document.addEventListener('click', e => {
  const menu = e.target.closest('.menu')
  if (menu) menu.setAttribute('aria-expanded', document.querySelector('#navigation').classList.toggle('open'))
  const reveal = e.target.closest('[data-password]')
  if (reveal) {
    const field = document.querySelector('#password')
    const show = field.type === 'password'
    field.type = show ? 'text' : 'password'
    reveal.setAttribute('aria-label', show ? 'Hide password' : 'Show password')
    reveal.firstElementChild.textContent = document.body.classList.contains('web') ? (show ? '◎' : '◉') : (show ? 'visibility_off' : 'visibility')
  }
})
window.addEventListener('load', () => {
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) if (entry.isIntersecting) {
      entry.target.classList.add('shown')
      observer.unobserve(entry.target)
    }
  })
  document.querySelectorAll('.reveal').forEach(el => observer.observe(el))
  const hero = document.querySelector('.hero')
  if (hero && matchMedia('(pointer:fine) and (prefers-reduced-motion:no-preference)').matches) {
    const move = (x,y) => {
      hero.style.setProperty('--dx', x+'px')
      hero.style.setProperty('--dy', y+'px')
    }
    hero.onpointermove = e => move((e.clientX/innerWidth-.5)*23,(e.clientY/innerHeight-.5)*17)
    hero.onpointerleave = () => move(0,0)
  }
})
