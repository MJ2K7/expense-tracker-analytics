import React, { lazy, Suspense, useEffect, useState } from 'react'
import ReactDOM from 'react-dom/client'
import type { Session } from '@supabase/supabase-js'
import { isSupabaseConfigured, supabase } from './lib/supabase'
import Landing from './Landing'
import Auth from './Auth'
import '@fontsource/inter/latin-400.css'
import '@fontsource/inter/latin-500.css'
import '@fontsource/inter/latin-600.css'
import '@fontsource/inter/latin-700.css'
import './styles.css'
import './responsive.css'

const App = lazy(() => import('./App'))

function Root() {
  const [session, setSession] = useState<Session | null>(null)
  const [ready, setReady] = useState(!isSupabaseConfigured)
  const [route, setRoute] = useState(location.hash)

  useEffect(() => {
    const navigate = () => setRoute(location.hash)
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])

  useEffect(() => {
    if (!isSupabaseConfigured) return
    const { data: { subscription } } = supabase.auth.onAuthStateChange(
      (_event: string, next: Session | null) => {
        setSession(next)
        setReady(true)
      }
    )
    return () => subscription.unsubscribe()
  }, [])

  const page = session ? 'account' : ['#login', '#signup', '#demo'].includes(route) ? route : 'home'
  useEffect(() => {
    if (page === 'home' && ['#features', '#how-it-works', '#faq'].includes(route)) {
      document.getElementById(route.slice(1))?.scrollIntoView()
    } else {
      window.scrollTo({top: 0, behavior: 'instant'})
    }
  }, [page, route, ready])

  const loading = <div role="status" className="loading"><img src="/mark.svg" alt="Loading Savingwise" /></div>
  if (!ready) return loading
  if (session || page === '#demo') {
    return <Suspense fallback={loading}>
      <App key={session?.user.id || 'demo'} user={session?.user} />
    </Suspense>
  }
  if (page === '#login' || page === '#signup') return <Auth key={page} signup={page === '#signup'} />
  return <Landing />
}

ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><Root /></React.StrictMode>)