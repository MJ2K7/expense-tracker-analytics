import { useEffect, useMemo, useRef, useState } from 'react'
import {
  ArrowDownLeft, ArrowUpRight, CalendarDays, ChevronDown, Download, LogOut, Plus,
  Search, Trash2, X, Utensils, Car, ShoppingBag, House, HeartPulse,
  GraduationCap, Clapperboard, Receipt, Wallet, Banknote, Check
} from 'lucide-react'
import { supabase } from './lib/supabase'
import { Brand } from './Brand'
import { categories, colors, exportRows, localDate, money, periods, samples, summary } from './finance'
import type { Tx, Period } from './finance'
import Insights from './Insights'
import './dashboard.css'

const icons = [Utensils,Car,ShoppingBag,House,Receipt,HeartPulse,GraduationCap,Clapperboard,Wallet]
type User = { id: string; email?: string }
type Popup = 'add' | Tx | null

export default function App({user}: {user?:User}) {
  const [rows,setRows] = useState<Tx[]>(()=> user ? [] : samples())
  const [loading,setLoading] = useState(!!user)
  const [failed,setFailed] = useState(false)
  const [retry,setRetry] = useState(0)
  const [query,setQuery] = useState('')
  const [period,setPeriod] = useState<Period>('This month')
  const [filter,setFilter] = useState('All')
  const [popup,setPopup] = useState<Popup>(null)
  const [type,setType] = useState<Tx['type']>('expense')
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const [message,setMessage] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)
  const userId = user?.id
  const today = localDate()

  useEffect(()=>{
    if (!userId) return
    let current = true
    async function load() {
      setLoading(true)
      setFailed(false)
      try {
        const result: Tx[] = []
        const size = 500
        for (let start=0; ; start+=size) {
          const { data,error } = await supabase.from('transactions')
            .select('id,title,category,date,amount,type').eq('user_id',userId)
            .order('date',{ascending:false}).order('id').range(start,start+size-1)
          if (!current) return
          if (error) throw error
          result.push(...(data as Tx[]).map(t=>({...t,amount:Number(t.amount)})))
          if (data.length<size) break
        }
        setRows(result)
      } catch {
        if (current) setFailed(true)
      } finally {
        if (current) setLoading(false)
      }
    }
    load()
    return ()=>{current=false}
  }, [userId,retry])

  useEffect(()=>{
    setError('')
    if (popup) dialog.current?.showModal()
    else dialog.current?.close()
  },[popup])

  useEffect(()=>{
    if (!message) return
    const timer = setTimeout(()=>setMessage(''),3500)
    return ()=>clearTimeout(timer)
  },[message])

  const data = useMemo(()=>summary(rows,period),[rows,period,today])
  const visible = data.list.filter(t=>(filter==='All' || t.type===filter.toLowerCase())
    && (t.title+' '+t.category).toLowerCase().includes(query.trim().toLowerCase()))
    .sort((a,b)=>b.date.localeCompare(a.date))

  async function add(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy) return
    const form = new FormData(e.currentTarget)
    const tx = {
      title:String(form.get('title')).trim(), amount:Number(form.get('amount')),
      date:String(form.get('date')), category:type==='income' ? 'Income' : String(form.get('category')), type
    }
    if (!tx.title || !Number.isFinite(tx.amount) || tx.amount<=0) {
      setError('Enter a description and a positive amount.')
      return
    }
    setBusy(true)
    setError('')
    try {
      let next: Tx
      if (userId) {
        const { data:saved, error } = await supabase.from('transactions').insert({...tx,user_id:userId}).select().single()
        if (error) throw error
        next = {...saved,amount:Number(saved.amount)}
      } else {
        next = {...tx,id:'demo-'+crypto.randomUUID()}
      }
      setRows(prev=>[next,...prev])
      if (!summary([next],period).list.length) setPeriod('All time')
      setQuery('')
      setFilter('All')
      setPopup(null)
      setMessage(userId ? 'Transaction saved' : 'Transaction added to demo')
    } catch {
      setError('Could not save your transaction. Please try again.')
    } finally { setBusy(false) }
  }

  async function remove(tx: Tx) {
    if (busy) return
    setBusy(true)
    setError('')
    try {
      if (userId) {
        const { error } = await supabase.from('transactions').delete().eq('id',tx.id).eq('user_id',userId)
        if (error) throw error
      }
      setRows(prev=>prev.filter(t=>t.id!==tx.id))
      setPopup(null)
      setMessage('Transaction deleted')
    } catch {
      setError('Could not delete this transaction. Please try again.')
    } finally { setBusy(false) }
  }

  async function leave() {
    if (userId) {
      const {error} = await supabase.auth.signOut()
      if (error) { setMessage('Sign out failed. Please try again.'); return }
    }
    location.hash='home'
  }

  return <div className="dashboard">
    <header className="top wrap">
      <Brand href={user ? '#overview' : '#home'}/>
      <nav aria-label="Dashboard">
        <button onClick={()=>window.scrollTo({top:0})}>Overview</button>
        <button onClick={()=>document.getElementById('transactions')?.scrollIntoView()}>Transactions</button>
      </nav>
      <div className="actions">
        {user ? <span className="account" title={user.email}>{user.email}</span> : <a className="login" href="#signup">Sign up</a>}
        <button className="action secondary" onClick={leave}><LogOut/>{user ? 'Sign out' : 'Exit demo'}</button>
      </div>
    </header>
    <main className="wrap" id="overview">
      {!user && <div className="notice"><span className="demo-label">Live demo</span>Sample data only. Changes reset when you leave.</div>}
      <div className="row heading">
        <h1>Overview</h1>
        <div className="actions">
          <label className="period"><CalendarDays size={16}/>{period}<ChevronDown size={15}/>
            <select aria-label="Summary period" value={period} onChange={e=>setPeriod(e.target.value as Period)}>
              {periods.map(p=><option key={p}>{p}</option>)}
            </select>
          </label>
          <button className="action primary" disabled={loading || failed} onClick={()=>{setType('expense');setPopup('add')}}><Plus/>Add transaction</button>
        </div>
      </div>
      {loading ? <div className="surface empty" role="status">Loading your transactions…</div> :
        failed ? <div className="surface empty" role="alert">We couldn’t load your transactions.<button className="action secondary" onClick={()=>setRetry(retry+1)}>Retry</button></div> :
        <>
          <div className="surface"><Insights data={data}/></div>
          <section className="records surface" id="transactions">
            <div className="row"><h2>Transactions</h2><button className="action secondary" title="Export all transactions" disabled={!rows.length} onClick={()=>exportRows(rows)}><Download/> Export CSV</button></div>
            <div className="row tools">
              <label className="search"><Search size={18}/><input aria-label="Search transactions" type="search" placeholder="Search transactions" value={query} onChange={e=>setQuery(e.target.value)}/></label>
              <div className="tabs">{['All','Expense','Income'].map(f=><button key={f} aria-pressed={filter===f} onClick={()=>setFilter(f)}>{f}</button>)}</div>
            </div>
            {visible.length ? <table>
              <thead><tr><th>Description</th><th>Category</th><th>Date</th><th>Amount</th><th aria-label="Actions"/></tr></thead>
              <tbody>{visible.map(tx=>{
                const idx = categories.indexOf(tx.category)
                const income = tx.type==='income'
                const Icon = income ? Banknote : icons[idx] || Wallet
                const color = income ? '#49e2b0' : colors[idx] || colors[8]
                const date = new Date(tx.date+'T00:00:00').toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})
                return <tr key={tx.id}>
                  <td><div className="record"><span style={{background:color+'1a',color}}><Icon size={18}/></span>
                    <div>{tx.title}<small>{tx.category} · {date}</small></div></div></td>
                  <td>{tx.category}</td><td>{date}</td>
                  <td className={income ? 'in' : 'out'}>{income ? '+' : '−'}{money(tx.amount)}</td>
                  <td><button className="icon remove" aria-label={'Delete '+tx.title} onClick={()=>setPopup(tx)}><Trash2/></button></td>
                </tr>
              })}</tbody>
            </table> : <div className="empty"><Receipt/>{data.list.length ? 'No matches. Try another search or filter.' : 'No transactions in this period. Add an entry or change the period.'}</div>}
            <div className="table-note">Showing {visible.length} of {data.list.length} transactions</div>
          </section>
        </>}
    </main>
    {message && <div className="toast" role="status"><Check size={16}/>{message}</div>}
    <dialog ref={dialog} className="surface modal" aria-labelledby="modal-title" onCancel={e=>{e.preventDefault();if(!busy)setPopup(null)}}
      onClick={e=>{if(e.target===dialog.current && !busy)setPopup(null)}}>
      {popup && <div className="modal-inner">
        <div className="row">
          <h2 id="modal-title">{popup==='add' ? 'Add transaction' : 'Delete transaction?'}</h2>
          <button className="icon" disabled={busy} aria-label="Close" onClick={()=>setPopup(null)}><X/></button>
        </div>
        {popup==='add' ? <form onSubmit={add}>
          <div className="tabs type">
            <button type="button" aria-pressed={type==='expense'} onClick={()=>setType('expense')}><ArrowUpRight/>Expense</button>
            <button type="button" aria-pressed={type==='income'} onClick={()=>setType('income')}><ArrowDownLeft/>Income</button>
          </div>
          <label>Description<input name="title" required maxLength={70} placeholder={type==='income' ? 'e.g. Salary' : 'e.g. Groceries'}/></label>
          <label>Amount (₹)<input name="amount" type="number" inputMode="decimal" required min="0.01" max="9999999999.99" step="0.01" placeholder="0.00"/></label>
          {type==='expense' && <label>Category<select name="category">{categories.map(c=><option key={c}>{c}</option>)}</select></label>}
          <label>Date<input name="date" type="date" defaultValue={today} required/></label>
          {error && <p role="alert">{error}</p>}
          <button disabled={busy} className="action primary">{busy ? 'Saving…' : 'Save transaction'}<Check/></button>
        </form> : <>
          <p>Remove “{popup.title}” for {money(popup.amount)}? This action is permanent.</p>
          {error && <p role="alert">{error}</p>}
          <div className="actions"><button disabled={busy} className="action secondary" onClick={()=>setPopup(null)}>Cancel</button>
            <button disabled={busy} className="action danger" onClick={()=>remove(popup)}>Delete</button>
          </div>
        </>}
      </div>}
    </dialog>
  </div>
}