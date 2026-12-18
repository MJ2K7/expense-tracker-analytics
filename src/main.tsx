import React,{useEffect,useState} from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import Auth from './Auth';
import { supabase, isSupabaseConfigured } from './lib/supabase';
import './styles.css';

function Landing({onGetStarted,onLogin}:{onGetStarted:()=>void;onLogin:()=>void}){
 return <div className="landing-page">
  <nav className="landing-nav">
   <a className="landing-logo" href="#home"><span className="brand-icon">₹</span><b>Savingwise</b></a>
   <div className="landing-nav-actions"><a href="#features">Features</a><a href="#how-it-works">How it works</a><button className="landing-login" onClick={onLogin}>Log in</button><button className="primary" onClick={onGetStarted}>Get started <span>→</span></button></div>
  </nav>
  <main className="landing-main" id="home">
   <section className="landing-hero">
    <div className="landing-copy"><span className="landing-kicker">YOUR MONEY, IN ONE CLEAR VIEW</span><h1>Make every rupee<br/> <em>make sense.</em></h1><p>Savingwise is a personal expense tracker that helps you record income and spending, understand where your money goes, and make more informed everyday financial decisions.</p><div className="landing-ctas"><button className="primary" onClick={onGetStarted}>Start tracking <span>→</span></button><a href="#features">Explore features ↓</a></div><div className="landing-trust"><span>✓ Simple transaction tracking</span><span>✓ Private account-based records</span></div></div>
    <div className="landing-preview"><div className="preview-top"><div><small>YOUR FINANCES AT A GLANCE</small><h3>Overview</h3></div><span className="preview-period">Monthly view</span></div><div className="preview-stats"><div><small>Total income</small><b>₹45,000</b><i>↗</i></div><div><small>Total expenses</small><b>₹18,500</b><i className="down">↘</i></div></div><div className="preview-chart"><div className="preview-chart-head"><b>Monthly cashflow</b><small>Illustrative preview</small></div><div className="chart-bars">{[38,58,45,76,54,88,66,48,72,58,92,68].map((h,i)=><span key={i} style={{height:h+'%'}}/>)}</div><div className="preview-months"><span>Jan</span><span>Apr</span><span>Aug</span><span>Dec</span></div></div><div className="preview-bottom"><span><i/> Income</span><span><i/> Expenses</span><b>Track. Review. Improve.</b></div></div>
   </section>
   <section className="landing-features" id="features"><div className="landing-section-heading"><span className="landing-kicker">WHAT YOU CAN DO</span><h2>A clearer picture of your money.</h2><p>All the essentials to keep your personal finances organised.</p></div><div className="feature-grid">
    <article><span className="feature-icon">↗</span><h3>Track income & expenses</h3><p>Add transactions, choose categories, and keep a record of money coming in and going out.</p></article>
    <article><span className="feature-icon">▥</span><h3>Understand your cashflow</h3><p>View monthly income and spending charts to spot patterns over time.</p></article>
    <article><span className="feature-icon">◉</span><h3>See category breakdowns</h3><p>Understand which spending categories account for your expenses.</p></article>
    <article><span className="feature-icon">⇩</span><h3>Search & export records</h3><p>Find transactions with search and filters, or export your records as a CSV file.</p></article>
   </div></section>
   <section className="landing-how" id="how-it-works"><div><span className="landing-kicker">GET STARTED IN MINUTES</span><h2>Small steps.<br/><em>Better awareness.</em></h2><p>Use Savingwise as a simple place to maintain your personal transaction history.</p></div><ol><li><b>01</b><span><strong>Create your account</strong><small>Sign up or log in to your private workspace.</small></span></li><li><b>02</b><span><strong>Add your transactions</strong><small>Record income and expenses with a date and category.</small></span></li><li><b>03</b><span><strong>Review your dashboard</strong><small>Use summaries and charts to understand your cashflow.</small></span></li></ol></section>
   <section className="landing-bottom"><span className="landing-kicker">TAKE CONTROL OF YOUR RECORDS</span><h2>Ready to get a clearer view?</h2><p>Create your Savingwise account and start organising your transactions.</p><button className="primary" onClick={onGetStarted}>Get started with Savingwise →</button></section>
   <footer className="landing-footer"><a className="landing-logo" href="#home"><span className="brand-icon">₹</span><b>Savingwise</b></a><span>Personal finance tracking, made clear.</span><small>Note: Savingwise is a manual expense tracker and does not connect to bank accounts or provide financial advice.</small></footer>
  </main>
 </div>;
}

function Root(){
 const [session,setSession]=useState<any>(null);
 const [ready,setReady]=useState(false);
 const [showAuth,setShowAuth]=useState(false);
 useEffect(()=>{if(!isSupabaseConfigured){setReady(true);return;}supabase.auth.getSession().then(({data})=>{setSession(data.session);setReady(true)});const {data:{subscription}}=supabase.auth.onAuthStateChange((_event,next)=>setSession(next));return()=>subscription.unsubscribe()},[]);
 if(!isSupabaseConfigured)return <div className="auth-page"><section className="auth-card"><div className="auth-brand"><span className="brand-icon">₹</span><b>Savingwise</b></div><h1>One quick setup step</h1><p>Connect your Supabase project to enable secure accounts and cloud-saved transactions. Follow the setup guide in the repository README.</p><a className="primary auth-link" href="https://supabase.com/dashboard" target="_blank" rel="noreferrer">Open Supabase</a></section></div>;
 if(!ready)return <div className="auth-page"><p>Loading Savingwise…</p></div>;
 if(!session)return showAuth?<div><div className="auth-back"><button onClick={()=>setShowAuth(false)}>← Back to Savingwise</button></div><Auth/></div>:<Landing onGetStarted={()=>setShowAuth(true)} onLogin={()=>setShowAuth(true)}/>;
 return <App userId={session.user.id} userEmail={session.user.email||'Account'} onSignOut={()=>supabase.auth.signOut()}/>;
}
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><Root/></React.StrictMode>);
