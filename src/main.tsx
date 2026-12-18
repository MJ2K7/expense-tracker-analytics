import React,{useEffect,useState} from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import Auth from './Auth';
import { supabase, isSupabaseConfigured } from './lib/supabase';
import './styles.css';
function Root(){
 const [session,setSession]=useState<any>(null);
 const [ready,setReady]=useState(false);
 useEffect(()=>{if(!isSupabaseConfigured){setReady(true);return;}supabase.auth.getSession().then(({data})=>{setSession(data.session);setReady(true)});const {data:{subscription}}=supabase.auth.onAuthStateChange((_event,next)=>setSession(next));return()=>subscription.unsubscribe()},[]);
 if(!isSupabaseConfigured)return <div className="auth-page"><section className="auth-card"><div className="auth-brand"><span className="brand-icon">₱</span><b>Pennywise</b></div><h1>One quick setup step</h1><p>Connect your Supabase project to enable secure accounts and cloud-saved transactions. Follow the setup guide in the repository README.</p><a className="primary auth-link" href="https://supabase.com/dashboard" target="_blank" rel="noreferrer">Open Supabase</a></section></div>;
 if(!ready)return <div className="auth-page"><p>Loading Pennywise…</p></div>;
 if(!session)return <Auth/>;
 return <App userId={session.user.id} userEmail={session.user.email||'Account'} onSignOut={()=>supabase.auth.signOut()}/>;
}
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><Root/></React.StrictMode>);
