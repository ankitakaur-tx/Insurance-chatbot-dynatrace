import React, {useEffect, useState} from 'react';
import {useMsal} from '@azure/msal-react';

const API = import.meta.env.VITE_API_BASE_URL || 'http://localhost:7767';

function App({msal}) {
 const [token,setToken]=useState(localStorage.getItem('token')||'');
 const [user,setUser]=useState(JSON.parse(localStorage.getItem('user')||'null'));
 const [mode,setMode]=useState('signin');
 const [auth,setAuth]=useState({name:'',email:'',password:''});
 const [question,setQuestion]=useState('');
 const [messages,setMessages]=useState([]);
 const [conversationId,setConversationId]=useState(null);
 const [busy,setBusy]=useState(false);
 const [notice,setNotice]=useState('');
 const msalContext = msal ? useMsal() : null;

 const headers=()=>({'Content-Type':'application/json', ...(token?{Authorization:`Bearer ${token}`}:{})});
 const request=async(path,opts={})=>{
   const r=await fetch(`${API}${path}`,{...opts,headers:{...headers(),...(opts.headers||{})}});
   const data=await r.json(); if(!r.ok) throw new Error(data.detail||'Request failed'); return data;
 };
 const saveSession=(data)=>{setToken(data.access_token);setUser(data.user);localStorage.setItem('token',data.access_token);localStorage.setItem('user',JSON.stringify(data.user));};
 const submitAuth=async(e)=>{
   e.preventDefault();setNotice('');
   try { const data=await request(mode==='signup'?'/api/auth/signup':'/api/auth/signin',{method:'POST',body:JSON.stringify(auth)});saveSession(data); }
   catch(err){setNotice(err.message);}
 };
 const sso=async()=>{
   if(!msalContext){setNotice('Configure VITE_ENTRA_CLIENT_ID and VITE_ENTRA_TENANT_ID to enable Microsoft SSO.');return;}
   try {
     const login=await msalContext.instance.loginPopup({scopes:['openid','profile','email']});
     const result=await msalContext.instance.acquireTokenSilent({scopes:['openid','profile','email'],account:login.account});
     const r=await fetch(`${API}/api/auth/sso/exchange`,{method:'POST',headers:{Authorization:`Bearer ${login.idToken}`}});
     const data=await r.json();if(!r.ok)throw new Error(data.detail||'SSO failed');saveSession(data);
   } catch(err){setNotice(err.message);}
 };
 const logout=()=>{localStorage.clear();setToken('');setUser(null);setMessages([]);setConversationId(null);};
 const sendChat=async(e)=>{
   e?.preventDefault(); if(!question.trim())return;const q=question;setQuestion('');setMessages(m=>[...m,{role:'user',text:q}]);setBusy(true);
   try {const data=await request('/api/chat',{method:'POST',body:JSON.stringify({question:q,conversation_id:conversationId})});setConversationId(data.conversation_id);setMessages(m=>[...m,{role:'assistant',text:data.answer,docs:data.retrieved_documents}]);}
   catch(err){setMessages(m=>[...m,{role:'assistant',text:`Error: ${err.message}`}]);} finally{setBusy(false);}
 };
 if(!token) return <div className="auth-shell"><div className="auth-card"><div className="brand-mark">S</div><p className="eyebrow">SECUREHEALTH</p><h1>{mode==='signup'?'Create your account':'Welcome back'}</h1><p className="muted">Insurance support, policy information and claims guidance.</p>
 <form onSubmit={submitAuth}>{mode==='signup'&&<label>Full name<input required value={auth.name} onChange={e=>setAuth({...auth,name:e.target.value})}/></label>}<label>Email<input type="email" required value={auth.email} onChange={e=>setAuth({...auth,email:e.target.value})}/></label><label>Password<input type="password" minLength="8" required value={auth.password} onChange={e=>setAuth({...auth,password:e.target.value})}/></label><button className="primary">{mode==='signup'?'Create account':'Sign in'}</button></form>
 <div className="or">OR</div><button className="secondary" onClick={sso}>Continue with Microsoft SSO</button>{notice&&<p className="error">{notice}</p>}<p className="switch">{mode==='signup'?'Already registered?':'New here?'} <a onClick={()=>{setMode(mode==='signup'?'signin':'signup');setNotice('')}}>{mode==='signup'?'Sign in':'Create account'}</a></p><p className="tiny">Demo authentication uses in-memory accounts. Do not use real passwords.</p></div></div>;
 return <div className="app"><aside className="sidebar"><div className="logo"><span className="brand-mark small">S</span><div><b>SecureHealth</b><small>CLIENT CHATBOT DEMO</small></div></div><div className="nav-label">WORKSPACE</div><button className="nav active">◉ &nbsp; Insurance chatbot</button><div className="side-bottom"><div className="avatar">{(user?.name||'U')[0].toUpperCase()}</div><div className="user-meta"><b>{user?.name}</b><small>{user?.email}</small></div><button className="logout" onClick={logout}>↪</button></div></aside>
 <main className="main"><header><div><span className="eyebrow">INSURANCE ASSISTANT</span><h2>How can we help today?</h2></div><div className="status"><i/> Demo environment</div></header>
 {notice&&<div className="notice">{notice}<button onClick={()=>setNotice('')}>×</button></div>}
 <section className="chat-layout"><div className="chat-intro"><div className="hero-icon">✳</div><h3>Your insurance questions, answered clearly.</h3><p>Ask about hospitalization, waiting periods, cashless claims or claim documents. This demo uses synthetic sample policy information.</p><div className="suggestions">{['Does my policy cover emergency hospitalization?','How do I use cashless treatment?','What documents are needed for reimbursement?'].map(s=><button onClick={()=>setQuestion(s)}>{s} ↗</button>)}</div></div><div className="chat-panel"><div className="chat-top"><b>SecureHealth Assistant</b><span>● Online</span></div><div className="messages">{messages.length===0?<div className="empty-chat"> <div className="hero-icon">✳</div><b>Start a conversation</b><small>Ask a question about your health insurance.</small></div>:messages.map((m,i)=><div className={`bubble ${m.role}`} key={i}><small>{m.role==='user'?'YOU':'SECUREHEALTH'}</small><p>{m.text}</p>{m.docs&&<details><summary>Retrieved policy context</summary>{m.docs.map(d=><p>{d.topic}: {d.text}</p>)}</details>}</div>)}{busy&&<div className="typing">Assistant is preparing an answer…</div>}</div><form className="composer" onSubmit={sendChat}><input value={question} onChange={e=>setQuestion(e.target.value)} placeholder="Ask an insurance question…"/><button className="primary" disabled={busy}>Send ↑</button></form></div></section>
 <footer>Demo only · Synthetic insurance content · Not an insurance coverage decision</footer></main></div>;
}
export default App;
