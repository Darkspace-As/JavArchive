import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { api, errorText, kinds } from './api'
import type { Identity, Kind, Ref } from './api'
import { useData } from './hooks'
import { Page, State } from './components'
import { Library } from './pages/Library'
import { References } from './pages/References'
import { DataCenter } from './pages/DataCenter'
import { Plugins } from './pages/Plugins'
import { SourceProfiles } from './pages/SourceProfiles'
import { Tasks } from './pages/Tasks'
import { Review } from './pages/Review'
import { Quality } from './pages/Quality'
import { Personal } from './pages/Personal'
import './style.css'

type View = 'home'|'works'|Kind|'data'|'plugins'|'collection'|'tasks'|'review'|'quality'|'personal'|'settings'
type Filter = {kind: Kind;id: string;name: string}
const menu: [View,string][] = [['home','首页概览'],['works','作品资料库'],['personal','个人空间'],
  ...Object.entries(kinds) as [Kind,string][],['data','数据中心'],['plugins','插件中心'],['collection','数据采集中心'],['tasks','后台任务中心'],['review','数据冲突审核'],['quality','数据质量中心'],['settings','系统设置']]
function Login({onLogin}: {onLogin:(user:Identity)=>void}) {
  const [username,setName]=useState('admin');const [password,setPassword]=useState('')
  const [busy,setBusy]=useState(false);const [error,setError]=useState('')
  return <div className="login"><form className="panel form" onSubmit={async e=>{e.preventDefault();setBusy(true);setError('')
    try{onLogin(await api<Identity>('/auth/login','POST',{username,password}))}
    catch(e){setError(errorText(e))}finally{setPassword('');setBusy(false)}}}>
    <div className="brand">JavArchive</div><h1>登录你的资料空间</h1><p>私有 · 自托管 · 资料管理</p>
    <label>管理员账号<input autoComplete="username" required value={username} onChange={e=>setName(e.target.value)}/></label>
    <label>密码<input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)}/></label>
    <button className="primary" disabled={busy}>{busy?'登录中…':'登录'}</button>{error&&<p className="error" role="alert">{error}</p>}
  </form></div>
}
function Home({navigate}:{navigate:(v:View)=>void}) {
  const stats=useData<Record<string,number>>('/stats')
  return <Page title="工作台" caption="真实数据库概览 · JavArchive v0.6.0">
    <State loading={stats.loading} error={stats.error}>
      <div className="stats">{([['works','作品资料'],['people','人员'],['studios','制作商'],['tags','标签'],['archived','归档作品']] as const).map(([key,label])=>
        <button className="stat" key={key} onClick={()=>navigate(key==='archived'?'works':key)}><span>{label}</span><strong>{stats.data?.[key]??'—'}</strong></button>)}</div>
    </State><div className="panel"><h2>开始管理</h2><p>创建字典、录入作品，或从合法持有的结构化资料导入。</p>
      <div className="toolbar"><button className="primary" onClick={()=>navigate('works')}>打开资料库</button><button onClick={()=>navigate('data')}>数据导入</button></div></div>
  </Page>
}
function Settings({theme,change}:{theme:string;change:(t:string)=>void}) {
  const health=useData<{version:string;database:string}>('/health')
  return <Page title="系统设置" caption="本机工作区偏好"><div className="panel form">
    <label>显示主题<select value={theme} onChange={e=>change(e.target.value)}><option value="system">跟随系统</option><option value="light">浅色</option><option value="dark">深色</option></select></label>
    <State loading={health.loading} error={health.error}><p>后端版本：{health.data?.version} · 数据库：{health.data?.database}</p></State>
    <p>当前为单管理员、本机部署版本；独立 Worker 和定时调度器已加入；真实在线来源仍待接入。</p></div></Page>
}
function App() {
  const [user,setUser]=useState<Identity|null>(null);const [ready,setReady]=useState(false)
  const [view,setView]=useState<View>('home');const [filter,setFilter]=useState<Filter|undefined>()
  const [theme,setTheme]=useState(()=>localStorage.getItem('javarchive-theme')||'system')
  const [error,setError]=useState('');const [retry,setRetry]=useState(0)
  useEffect(()=>{let active=true;setReady(false);setError('')
    api<Identity>('/auth/me').then(u=>{if(active)setUser(u)}).catch(e=>{if(active){setUser(null);if(errorText(e)!=='Login required'&&errorText(e)!=='Session expired or invalid')setError(errorText(e))}}).finally(()=>{if(active)setReady(true)})
    const expire=()=>{setUser(null);setView('home');setFilter(undefined)}
    window.addEventListener('session-expired',expire)
    return()=>{active=false;window.removeEventListener('session-expired',expire)}
  },[retry])
  useEffect(()=>{document.documentElement.dataset.theme=theme;localStorage.setItem('javarchive-theme',theme)},[theme])
  const navigate=(v:View)=>{setFilter(undefined);setView(v)}
  const related=(kind:Kind,ref:Ref)=>{setFilter({kind,id:ref.id,name:ref.name});setView('works')}
  if(!ready)return <div className="login"><p role="status">检查登录状态…</p></div>
  if(!user)return <>{error&&<div className="notice">{error} <button onClick={()=>setRetry(n=>n+1)}>重试</button></div>}<Login onLogin={u=>{setUser(u);setError('');setView('home')}}/></>
  return <div className="shell"><aside><div className="brand">JavArchive <small>0.6.0</small></div><nav aria-label="主导航">
    {menu.map(([id,label])=><button key={id} aria-current={view===id?'page':undefined} onClick={()=>navigate(id)}>{label}</button>)}</nav>
    <div className="account"><span>{user.username}</span><button onClick={async()=>{try{await api('/auth/logout','POST');setUser(null);setView('home');setFilter(undefined);setError('')}catch(e){setError(errorText(e))}}}>退出</button></div></aside>
    <main>{error&&<p className="error">{error}</p>}{view==='home'?<Home navigate={navigate}/>:view==='works'?<Library key={filter?.id??'all'} filter={filter} clearFilter={()=>setFilter(undefined)}/>:
      view==='data'?<DataCenter/>:view==='plugins'?<Plugins/>:view==='collection'?<SourceProfiles/>:view==='tasks'?<Tasks/>:view==='review'?<Review/>:view==='quality'?<Quality/>:view==='personal'?<Personal related={related}/>:view==='settings'?<Settings theme={theme} change={setTheme}/>:<References key={view} kind={view} related={related}/>}</main></div>
}
createRoot(document.getElementById('root')!).render(<StrictMode><App/></StrictMode>)
