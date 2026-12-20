import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react'
import { ArrowRight, ArrowUpRight, ChevronDown, Menu, Play, Plus, Sparkles, X } from 'lucide-react'
import { Brand, Flight } from './Brand'
import { samples, summary } from './finance'

const Insights = lazy(() => import('./Insights'))
const links = [['#features','Features'],['#how-it-works','How it works'],['#faq','FAQ']]
const faq = [
  ['Can I try Savingwise without signing up?', 'Yes. Open the live demo to try adding expenses, changing the date range and exporting a CSV. It uses sample data, and your changes disappear when you exit.'],
  ['Do I have to connect my bank?', 'No. You enter each transaction yourself. Savingwise never asks for bank passwords, card details or UPI PINs.'],
  ['Can I use it on my phone and laptop?', 'Yes. Sign in to the same account on either device to access the records you’ve saved.'],
  ['How do I take my data with me?', 'Open Transactions and choose Export CSV to download your records. You can open the file in Excel, Google Sheets or another spreadsheet app.']
]
const steps = [
  ['Create an account', 'Sign up with your email to keep your records together across devices.'],
  ['Log money in and out', 'Add a salary, a metro ride or a cup of chai. Pick a date and a category for each expense.'],
  ['See the patterns', 'Compare monthly cash flow, check your savings rate and find the categories that take up the most of your budget.']
]

export default function Landing() {
  const [menu,setMenu] = useState(false)
  const hero = useRef<HTMLElement>(null)
  const data = useMemo(()=>summary(samples(), 'This month'), [])
  useEffect(()=>{
    const sections = document.querySelectorAll('.reveal')
    if (!('IntersectionObserver' in window)) return
    const observer = new IntersectionObserver(entries=>entries.forEach(e=>{
      if (e.isIntersecting) {
        e.target.classList.add('shown')
        observer.unobserve(e.target)
      }
    }),{rootMargin:'0px 0px 40px'})
    sections.forEach(s=>observer.observe(s))
    return ()=>observer.disconnect()
  },[])
  function move(x: number,y: number) {
    const el = hero.current
    if (!el || !matchMedia('(pointer:fine) and (prefers-reduced-motion:no-preference)').matches) return
    el.style.setProperty('--dx', x+'px')
    el.style.setProperty('--dy', y+'px')
  }
  return <div className="landing" id="home" onKeyDown={e=>{if(e.key==='Escape') setMenu(false)}}>
    <header className="top wrap">
      <Brand/>
      <nav aria-label="Main" id="navigation" className={menu ? 'open' : ''}>
        {links.map(([href,label])=><a key={href} href={href} onClick={()=>setMenu(false)}>{label}</a>)}
      </nav>
      <div className="actions">
        <a className="login" href="#login">Log in</a>
        <a className="action light" href="#signup">Get started <ArrowUpRight/></a>
        <button className="icon menu" aria-label="Toggle navigation" aria-expanded={menu} aria-controls="navigation" onClick={()=>setMenu(!menu)}>
          {menu ? <X/> : <Menu/>}
        </button>
      </div>
    </header>
    <main>
      <section className="hero wrap" ref={hero}
        onPointerMove={e=>move((e.clientX/window.innerWidth-.5)*23,(e.clientY/window.innerHeight-.5)*17)}
        onPointerLeave={()=>move(0,0)}>
        <div className="copy">
          <span className="kicker"><Sparkles size={15}/> Personal finance, simplified</span>
          <h1>Make every<br/><em>rupee count.</em></h1>
          <p>Track your income, expenses and savings in one place. See exactly where your money goes.</p>
          <div className="actions">
            <a className="action primary" href="#signup">Get started free <ArrowRight/></a>
            <a className="action secondary" href="#demo"><Play size={16} fill="currentColor"/> Try live demo</a>
          </div>
        </div>
        <Flight/>
      </section>
      <section id="features" aria-label="Interactive dashboard preview with sample data" className="preview wrap surface">
        <Suspense fallback={<div className="chart-placeholder">Loading sample data…</div>}><Insights data={data} preview /></Suspense>
        <div className="preview-bottom">
          <span>Explore with sample data</span><a href="#demo">Open full demo <ArrowUpRight size={17}/></a>
        </div>
      </section>
      <div className="wrap">
        <section id="how-it-works" className="split reveal">
          <div><span className="overline">How it works</span><h2>From a receipt<br/>to a <em>clear picture.</em></h2></div>
          <ol>{steps.map(([name,body],i)=><li key={name}><span>0{i+1}</span><div><h3>{name}</h3><p>{body}</p></div></li>)}</ol>
        </section>
        <section id="faq" className="split reveal">
          <div><span className="overline">FAQ</span><h2>Good to know.</h2></div>
          <div>{faq.map(([q,a])=><details name="faq" key={q}><summary>{q}<Plus size={21}/></summary><p>{a}</p></details>)}</div>
        </section>
        <section className="final-cta surface reveal">
          <h2>Ready for <em>liftoff?</em></h2>
          <a className="action light" href="#signup">Get started free <ArrowRight/></a>
        </section>
      </div>
    </main>
    <footer className="wrap row">
      <Brand/><small>© {new Date().getFullYear()} Savingwise</small>
      <a href="#home">Back to top <ChevronDown size={16}/></a>
    </footer>
  </div>
}