import { StrictMode, useEffect, useState, useRef } from 'react'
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
import { System } from './pages/System'
import { LocaleProvider, initialLocale, readPreference, writePreference, useT } from './i18n'
import type { Locale } from './i18n'
import { initPwa, InstallPanel, ConnectionNotice } from './pwa'
import { readView, writeView } from './navigation'
import { AUTO_LOCK_KEY, autoLockEnabled, requiresReauth, markReauth } from './privacy'
import './style.css'

type View = 'home'|'works'|Kind|'data'|'plugins'|'collection'|'tasks'|'review'|'quality'|'personal'|'system'|'settings'
type Filter = {kind: Kind;id: string;name: string}
const menu: [View,string][] = [['home','首页概览'],['works','作品资料库'],['personal','个人空间'],
  ...Object.entries(kinds) as [Kind,string][],['data','数据中心'],['plugins','插件中心'],['collection','数据采集中心'],['tasks','后台任务中心'],['review','数据冲突审核'],['quality','数据质量中心'],['system','系统安全中心'],['settings','系统设置']]
const views=menu.map(([id])=>id)
function Login({onLogin,locale,setLocale}: {onLogin:(user:Identity)=>void;locale:Locale;setLocale:(v:Locale)=>void}) {
  const t=useT()
  const [username,setName]=useState('admin');const [password,setPassword]=useState('')
  const [busy,setBusy]=useState(false);const [error,setError]=useState('')
  return <div className="login"><form className="panel form" onSubmit={async e=>{e.preventDefault();setBusy(true);setError('')
    try{onLogin(await api<Identity>('/auth/login','POST',{username,password}))}
    catch(e){setError(errorText(e))}finally{setPassword('');setBusy(false)}}}>
    <div className="brand">JavArchive</div><label>{t("界面语言")}<select aria-label={t('界面语言')} value={locale} onChange={e=>setLocale(e.target.value as Locale)}><option value="zh-CN">简体中文</option><option value="en">English</option><option value="ja">日本語</option></select></label><h1>{t('登录你的资料空间')}</h1><p>{t('私有 · 自托管 · 资料管理')}</p>
    <label>{t('管理员账号')}<input autoComplete="username" required value={username} onChange={e=>setName(e.target.value)}/></label>
    <label>{t('密码')}<input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)}/></label>
    <button className="primary" disabled={busy}>{t(busy?'登录中…':'登录')}</button>{error&&<p className="error" role="alert">{error}</p>}
  </form></div>
}
function Home({navigate}:{navigate:(v:View)=>void}) {
  const t=useT()
  const stats=useData<Record<string,number>>('/stats')
  const personal=useData<{favorites:number;collections:number}>('/personal/summary')
  const quality=useData<{pending_conflicts:number}>('/quality/summary')
  return <Page title="工作台" caption="JavArchive · v1.0.0-rc.9">
    <div className="dashboard-hero"><div><small>JavArchive / {t('工作区')}</small><h2>{t('开始管理')}</h2><p>{t('创建字典、录入作品，或从合法持有的结构化资料导入。')}</p></div>
      <div className="toolbar"><button className="primary" onClick={()=>navigate('works')}>{t('打开资料库')}</button><button onClick={()=>navigate('data')}>{t('数据导入')}</button></div></div>
    <h2>{t('资料库概览')}</h2><State loading={stats.loading} error={stats.error}>
      <div className="stats">{([['works','作品资料'],['people','人员'],['studios','制作商'],['tags','标签'],['archived','归档作品']] as const).map(([key,label])=>
        <button className="stat" key={key} onClick={()=>navigate(key==='archived'?'works':key)}><span>{t(label)}</span><strong>{stats.data?.[key]??'—'}</strong></button>)}</div>
    </State>
    <h2>{t('个人空间')}</h2><State loading={personal.loading} error={personal.error}><div className="stats">
      <button className="stat" onClick={()=>navigate('personal')}><span>{t('收藏作品')}</span><strong>{personal.data?.favorites??'—'}</strong></button>
      <button className="stat" onClick={()=>navigate('personal')}><span>{t('收藏夹')}</span><strong>{personal.data?.collections??'—'}</strong></button>
    </div></State>
    <h2>{t('管理工具')}</h2><State loading={quality.loading} error={quality.error}><div className="stats"><button className="stat" onClick={()=>navigate('review')}><span>{t('待审核冲突')}</span><strong>{quality.data?.pending_conflicts??'—'}</strong></button></div></State>
    <div className="panel"><h2>{t('快速操作')}</h2><div className="toolbar">{(['collection','tasks','quality','system','settings'] as const).map(v=><button key={v} onClick={()=>navigate(v)}>{t(menu.find(m=>m[0]===v)![1])}</button>)}</div></div>
  </Page>
}
function Settings({theme,change,locale,setLocale,autoLock,setAutoLock,lock}:{
  theme:string;change:(t:string)=>void;locale:Locale;setLocale:(v:Locale)=>void;
  autoLock:boolean;setAutoLock:(v:boolean)=>void;lock:()=>void
}) {
  const t=useT(),health=useData<{version:string;database:string}>('/health')
  return <Page title="系统设置" caption="本机工作区偏好"><div className="panel form">
    <label>{t('显示主题')}<select value={theme} onChange={e=>change(e.target.value)}><option value="system">{t('跟随系统')}</option><option value="light">{t('浅色')}</option><option value="dark">{t('深色')}</option></select></label>
    <label>{t('界面语言')}<select aria-label={t('界面语言')} value={locale} onChange={e=>setLocale(e.target.value as Locale)}><option value="zh-CN">简体中文</option><option value="en">English</option><option value="ja">日本語</option></select></label>
    <small>{t('语言覆盖主要业务页面；部分动态提示和来源内容保留原文。')}</small>
    <State loading={health.loading} error={health.error}><p>{t('后端版本')}：{health.data?.version} · {t('数据库')}：{health.data?.database}</p></State>
    <p>{t('当前为单管理员、本机部署版本；授权在线来源须由服务器登记并验收。')}</p></div>
    <section className="panel form"><h2>{t('隐私保护')}</h2>
      <label className="inline"><input type="checkbox" checked={autoLock} onChange={e=>setAutoLock(e.target.checked)}/>{t('切到后台时锁定工作区')}</label>
      <small>{t('锁定会退出当前页面并要求重新登录；未保存的修改会丢失。')}</small>
      <button type="button" onClick={lock}>{t('锁定工作区')}</button>
    </section><InstallPanel/></Page>
}
const groups:[string,View[]][]=[['工作区',['home','works','personal']],['资料字典',['people','studios','publishers','series','tags','sources']],['管理工具',['data','plugins','collection','tasks','review','quality','system','settings']]]
const symbols:Partial<Record<View,string>>={home:'⌂',works:'▤',personal:'☆',people:'◉',studios:'▥',publishers:'▧',series:'≡',tags:'◇',sources:'↗',data:'⇅',plugins:'⊞',collection:'◎',tasks:'◷',review:'✓',quality:'▦',system:'◈',settings:'⚙'}
function Navigation({view,navigate}:{view:View;navigate:(v:View)=>void}){
  const t=useT()
  return <nav aria-label={t('主导航')} className="nav-groups">{groups.map(([label,ids])=><div className="nav-group" key={label}><h2>{t(label)}</h2>{ids.map(id=><button key={id} aria-current={view===id?'page':undefined} onClick={()=>navigate(id)}><span aria-hidden="true" className="nav-symbol">{symbols[id]}</span>{t(menu.find(m=>m[0]===id)![1])}</button>)}</div>)}</nav>
}
function MobileNav({view,navigate,logout,username}:{view:View;navigate:(v:View)=>void;logout:()=>void;username:string}){
  const t=useT(),dialog=useRef<HTMLDialogElement>(null)
  const close=()=>dialog.current?.close()
  useEffect(()=>{const mq=window.matchMedia('(min-width: 901px)');const change=()=>{if(mq.matches)dialog.current?.close()};mq.addEventListener('change',change);return()=>mq.removeEventListener('change',change)},[])
  return <><header className="mobile-header"><div className="brand">JavArchive</div><button onClick={()=>dialog.current?.showModal()} aria-label={t('更多')} aria-haspopup="dialog">☰</button></header>
    <nav className="mobile-bottom" aria-label={t('主导航')}>{(['home','works','personal'] as const).map(id=><button key={id} aria-current={view===id?'page':undefined} onClick={()=>navigate(id)}><span aria-hidden="true">{symbols[id]}</span><small>{t(menu.find(m=>m[0]===id)![1])}</small></button>)}<button aria-haspopup="dialog" onClick={()=>dialog.current?.showModal()}><span aria-hidden="true">⋯</span><small>{t('更多')}</small></button></nav>
    <dialog ref={dialog} className="mobile-drawer" aria-label={t('主导航')}><div className="drawer-top"><strong>JavArchive</strong><button autoFocus onClick={close}>{t('关闭')}</button></div><Navigation view={view} navigate={v=>{close();navigate(v)}}/><div className="account"><span>{username}</span><button onClick={()=>{close();logout()}}>{t('退出')}</button></div></dialog></>
}
function Workspace({locale,setLocale}:{locale:Locale;setLocale:(v:Locale)=>void}) {
  const t=useT()
  const [user,setUser]=useState<Identity|null>(null);const [ready,setReady]=useState(false)
  const [view,setView]=useState<View>(()=>readView(history.state,views));const [filter,setFilter]=useState<Filter|undefined>()
  const [theme,setTheme]=useState(()=>{const s=readPreference('javarchive-theme','system');return ['system','light','dark'].includes(s)?s:'system'})
  const [error,setError]=useState('');const [retry,setRetry]=useState(0)
  const [autoLock,setAutoLock]=useState(()=>autoLockEnabled(readPreference(AUTO_LOCK_KEY,'off')))
  const [initialLock]=useState(()=>requiresReauth(()=>window.sessionStorage))
  const locked=useRef(initialLock),locking=useRef(false)
  const storage=()=>window.sessionStorage
  useEffect(()=>{writePreference(AUTO_LOCK_KEY,autoLock?'on':'off')},[autoLock])
  useEffect(()=>{
    let active=true
    const controller=new AbortController()
    setReady(false);setError('')
    if(locked.current){
      setUser(null);setView('home');setFilter(undefined);writeView(history,'home',true);setReady(true)
    }else{
      api<Identity>('/auth/me','GET',undefined,false,controller.signal)
        .then(u=>{if(active&&!locked.current)setUser(u)})
        .catch(e=>{if(active&&!locked.current){setUser(null);if(errorText(e)!=='Login required'&&errorText(e)!=='Session expired or invalid')setError(errorText(e))}})
        .finally(()=>{if(active&&!locking.current)setReady(true)})
    }
    const expire=()=>{setUser(null);setView('home');setFilter(undefined);writeView(history,'home',true)}
    window.addEventListener('session-expired',expire)
    return()=>{active=false;controller.abort();window.removeEventListener('session-expired',expire)}
  },[retry])

  async function logout(){
    if(locking.current)return
    // Hide/unmount all authenticated views before attempting a network request.
    locking.current=true;locked.current=true;markReauth(storage,true)
    setUser(null);setView('home');setFilter(undefined);setReady(false);setError('')
    writeView(history,'home',true)
    const controller=new AbortController()
    const timeout=window.setTimeout(()=>controller.abort(),8000)
    try{
      await api('/auth/logout','POST',undefined,false,controller.signal)
    }catch{
      // Stay signed out locally even if server revocation could not be confirmed.
      setError('lock-revocation-unconfirmed')
    }finally{
      window.clearTimeout(timeout);locking.current=false;setReady(true)
    }
  }
  useEffect(()=>{
    if(!user||!autoLock)return
    const hide=()=>{if(document.visibilityState==='hidden')void logout()}
    const pageHide=()=>{void logout()}
    document.addEventListener('visibilitychange',hide)
    window.addEventListener('pagehide',pageHide)
    hide()
    return()=>{document.removeEventListener('visibilitychange',hide);window.removeEventListener('pagehide',pageHide)}
  },[user,autoLock])
  useEffect(()=>{document.documentElement.dataset.theme=theme;writePreference('javarchive-theme',theme)
    const media=window.matchMedia('(prefers-color-scheme: dark)')
    const update=()=>document.querySelector('meta[name="theme-color"]')?.setAttribute('content',theme==='dark'||(theme==='system'&&media.matches)?'#202124':'#f7f7f8')
    update();media.addEventListener('change',update);return()=>media.removeEventListener('change',update)
  },[theme])
  useEffect(()=>{
    if(!user)return
    writeView(history,view,true)
    const pop=()=>{setFilter(undefined);setView(readView(history.state,views));window.scrollTo(0,0)}
    window.addEventListener('popstate',pop)
    return()=>window.removeEventListener('popstate',pop)
  },[user])
  const focusMain=()=>{window.scrollTo(0,0);document.getElementById('main-content')?.focus({preventScroll:true})}
  const navigate=(v:View)=>{setFilter(undefined);if(v!==view)writeView(history,v);setView(v);focusMain()}
  const related=(kind:Kind,ref:Ref)=>{if(view!=='works')writeView(history,'works');setFilter({kind,id:ref.id,name:ref.name});setView('works');focusMain()}
  if(!ready)return <div className="login"><p role="status">{t('检查登录状态…')}</p></div>
  if(!user)return <>
    {error&&<div className="notice" role="alert">{error==='lock-revocation-unconfirmed'?t('本页已锁定，但未确认服务器会话已撤销。重新连接后请登录，并检查会话状态。'):error}
      {!locked.current&&<button onClick={()=>setRetry(n=>n+1)}>{t('重试')}</button>}</div>}
    <Login locale={locale} setLocale={setLocale} onLogin={u=>{
      locked.current=false;markReauth(storage,false);setUser(u);setError('');setView('home');writeView(history,'home',true)
    }}/>
  </>
  return <div className="shell"><a className="skip-link" href="#main-content">{t('跳转至内容')}</a><aside className="desktop-sidebar"><div className="brand">JavArchive <small>1.0.0-rc.9</small></div><Navigation view={view} navigate={navigate}/>
    <div className="account"><span>{user.username}</span><button onClick={()=>void logout()}>{t('退出')}</button></div></aside>
    <MobileNav view={view} navigate={navigate} logout={()=>void logout()} username={user.username}/>
    <main id="main-content" aria-label={t("主内容")} tabIndex={-1}><ConnectionNotice/>{error&&<p className="error">{error}</p>}{view==='home'?<Home navigate={navigate}/>:view==='works'?<Library key={filter?.id??'all'} filter={filter} clearFilter={()=>setFilter(undefined)}/>:
      view==='data'?<DataCenter/>:view==='plugins'?<Plugins/>:view==='collection'?<SourceProfiles/>:view==='tasks'?<Tasks/>:view==='review'?<Review/>:view==='quality'?<Quality/>:view==='personal'?<Personal related={related}/>:view==='system'?<System/>:view==='settings'?<Settings theme={theme} change={setTheme} locale={locale} setLocale={setLocale} autoLock={autoLock} setAutoLock={setAutoLock} lock={()=>void logout()}/>:<References key={view} kind={view} related={related}/>}</main></div>
}
function App(){
  const [locale,setLocale]=useState<Locale>(initialLocale)
  useEffect(()=>{document.documentElement.lang=locale;writePreference('javarchive-locale',locale)},[locale])
  return <LocaleProvider locale={locale}><Workspace locale={locale} setLocale={setLocale}/></LocaleProvider>
}
initPwa()
createRoot(document.getElementById('root')!).render(<StrictMode><App/></StrictMode>)
