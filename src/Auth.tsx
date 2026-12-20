import { useState } from 'react'
import { ArrowLeft, ArrowRight, Eye, EyeOff, LockKeyhole } from 'lucide-react'
import { supabase, isSupabaseConfigured } from './lib/supabase'
import { Brand, Flight } from './Brand'

export default function Auth({ signup }: { signup: boolean }) {
  const [busy, setBusy] = useState(false)
  const [reveal, setReveal] = useState(false)
  const [message, setMessage] = useState('')
  const [sent, setSent] = useState(false)

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy || !isSupabaseConfigured) return
    const form = new FormData(e.currentTarget)
    const credentials = { email: String(form.get('email')).trim(), password: String(form.get('password')) }
    setBusy(true)
    setMessage('')
    try {
      const { data, error } = signup
        ? await supabase.auth.signUp(credentials)
        : await supabase.auth.signInWithPassword(credentials)
      if (error) setMessage(error.message)
      else if (signup && !data.session) setSent(true)
    } catch {
      setMessage('Could not reach Savingwise. Check your connection and try again.')
    } finally {
      setBusy(false)
    }
  }

  return <main className="auth wrap">
    <div className="auth-side"><Brand /><Flight /></div>
    <section className="auth-box surface">
      <a className="back" href="#home"><ArrowLeft size={16}/> Back home</a>
      <h1>{sent ? 'Check your inbox' : signup ? 'Create your account' : 'Welcome back'}</h1>
      <p>{sent ? 'Follow the confirmation link in your email, then come back to log in.'
        : signup ? 'Start tracking your money with Savingwise.' : 'Log in to your Savingwise dashboard.'}</p>
      {sent ? <a href="#login" className="action primary">Go to login <ArrowRight /></a> :
        <form onSubmit={submit}>
          <label>Email address<input type="email" name="email" required autoComplete="email" placeholder="you@example.com" /></label>
          <label htmlFor="password">Password</label>
          <div className="password">
            <input id="password" type={reveal ? 'text' : 'password'} name="password" required minLength={6}
              autoComplete={signup ? 'new-password' : 'current-password'} placeholder="At least 6 characters" />
            <button className="icon" aria-label={reveal ? 'Hide password' : 'Show password'} type="button" onClick={() => setReveal(!reveal)}>
              {reveal ? <EyeOff /> : <Eye />}
            </button>
          </div>
          {!isSupabaseConfigured && <p role="alert">Account access is unavailable. You can still <a href="#demo">try the demo</a>.</p>}
          {message && <p role="alert">{message}</p>}
          <button className="action primary" disabled={busy || !isSupabaseConfigured}>
            {busy ? 'Please wait…' : signup ? 'Create account' : 'Log in'} <ArrowRight />
          </button>
          <p className="auth-switch">{signup ? 'Already have an account?' : 'New to Savingwise?'}{' '}
            <a href={signup ? '#login' : '#signup'}>{signup ? 'Log in' : 'Create account'}</a>
          </p>
        </form>}
      <small><LockKeyhole size={14} /> Private records. No bank connection needed.</small>
    </section>
  </main>
}