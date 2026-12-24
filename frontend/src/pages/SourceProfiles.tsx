import { useT } from '../i18n'
import { useState } from 'react'
import { api, errorText, query } from '../api'
import { useData } from '../hooks'
import { Page, Pager, State } from '../components'
import { SchedulePanel } from './SchedulePanel'

type Provider = {manifest:{id:string;name:string;version:string};capabilities:{modes:string[];fields:string[];offline:boolean};config_schema:Record<string,unknown>;feed_aliases:string[]}
type ProfileInput = {name:string;plugin_id:string;enabled:boolean;authorized:boolean;authorization_note:string;mode:string;fields:string[];config:Record<string,unknown>;min_interval_seconds:number;priority:number;merge_policy:'fill_only'|'priority'}
type Profile = ProfileInput & {id:string;last_preview_at:string|null;last_collection_at:string|null;sync_cursor:string|null;last_status:string|null;created_at:string}
type Result = {produced:number;works:Record<string,unknown>[];offline:boolean}
const modeNames:Record<string,string>={full:'全量样本',lookup:'指定编号',incremental:'增量',repair:'补全'}
const fieldNames:Record<string,string>={release_date:'发行日期',duration_minutes:'时长',description:'说明',source_reference:'来源记录'}
const blank:ProfileInput={name:'',plugin_id:'',enabled:false,authorized:false,authorization_note:'',mode:'full',fields:[],config:{},min_interval_seconds:60,priority:50,merge_policy:'fill_only'}

export function SourceProfiles() {
  const t=useT()
  const [page,setPage]=useState(0), [revision,refresh]=useState(0)
  const [editing,setEditing]=useState<Profile|'new'|null>(null)
  const size=30
  const providers=useData<Provider[]>('/source-profiles/providers')
  const profiles=useData<Profile[]>('/source-profiles'+query({limit:size,offset:page*size}),revision)
  const close=()=>{setEditing(null);refresh(n=>n+1)}
  if(editing!==null && providers.data) return <Editor key={editing==='new'?'new':editing.id} providers={providers.data} initial={editing==='new'?undefined:editing} close={close}/>
  return <Page title="数据采集中心" caption="独立配置经过审核的数据来源。支持离线插件与服务器登记的授权 JSON 来源、后台导入、定时更新与增量同步。" action={<button className="primary" disabled={!providers.data?.length} onClick={()=>setEditing('new')}>{t("＋ 新建来源")}</button>}>
    <State loading={providers.loading} error={providers.error}><div className="panel"><h2>{t("可用来源接口")}</h2>
      {providers.data?.map(p=><p key={p.manifest.id}>{p.manifest.name} · {p.capabilities.modes.map(m=>modeNames[m]??m).join(' / ')} · {p.capabilities.offline?'离线':'授权 HTTPS'}</p>)}
      <small>{t("请先在插件中心启用对应插件，再配置来源；所有新来源默认关闭。")}</small></div></State>
    <State loading={profiles.loading} error={profiles.error} empty={profiles.data?.length===0}>
      {profiles.data?.map(p=><div className="panel" key={p.id}><div className="toolbar"><strong>{p.name}</strong><span className="chip">{p.enabled?'已启用':'已停用'}</span><button onClick={()=>setEditing(p)}>{t("配置与预览")}</button></div>
        <p>{p.plugin_id} · {modeNames[p.mode]??p.mode} · 间隔 {p.min_interval_seconds} 秒</p>
        <small>最近预览：{p.last_preview_at?new Date(p.last_preview_at).toLocaleString():'尚未运行'} · {p.last_status??'—'}</small></div>)}
    </State><Pager page={page} size={size} count={profiles.data?.length??0} setPage={setPage}/>
  </Page>
}
function Editor({providers,initial,close}:{providers:Provider[];initial?:Profile;close:()=>void}) {
  const t=useT()
  const [saved,setSaved]=useState(initial)
  const [form,setForm]=useState<ProfileInput>(initial?{
    name:initial.name,plugin_id:initial.plugin_id,enabled:initial.enabled,authorized:initial.authorized,
    authorization_note:initial.authorization_note,mode:initial.mode,fields:initial.fields,config:initial.config,
    min_interval_seconds:initial.min_interval_seconds,priority:initial.priority,merge_policy:initial.merge_policy
  }:{...blank,plugin_id:providers[0]?.manifest.id??'',mode:providers[0]?.capabilities.modes[0]??'full'})
  const [config,setConfig]=useState(JSON.stringify(form.config,null,2))
  const [identifier,setIdentifier]=useState('')
  const [dirty,setDirty]=useState(!initial),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('')
  const [result,setResult]=useState<Result|null>(null)
  const provider=providers.find(p=>p.manifest.id===form.plugin_id)
  const tv = form.plugin_id === 'javarchive.tvmaze'
  function change(values:Partial<ProfileInput>){setForm(p=>({...p,...values}));setDirty(true);setResult(null)}
  async function save(){
    setBusy(true);setError('');setNotice('')
    try{
      const parsed:unknown=JSON.parse(config)
      if(!parsed||typeof parsed!=='object'||Array.isArray(parsed))throw new Error('配置必须是 JSON 对象')
      const body={...form,config:parsed}
      const p=await api<Profile>('/source-profiles'+(saved?'/'+saved.id:''),saved?'PUT':'POST',body)
      setSaved(p);setForm({...form,config:p.config,name:p.name});setConfig(JSON.stringify(p.config,null,2));setDirty(false);setResult(null);setNotice('配置已保存')
    }catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  async function preview(){
    if(!saved)return
    setBusy(true);setError('');setNotice('');setResult(null)
    try{
      setResult(await api<Result>('/source-profiles/'+saved.id+'/preview','POST',saved.mode==='lookup'?{identifier}:{}))
      setNotice('预览成功，未写入作品资料库或推进游标')
    }catch(e){setError(errorText(e))}
    finally{
      try{setSaved(await api<Profile>('/source-profiles/'+saved.id))}catch(e){setError(errorText(e))}
      setBusy(false)
    }
  }
  async function enqueue(){
    if(!saved||!window.confirm('提交后台导入任务？资料将按所选合并策略写入数据库。'))return
    setBusy(true);setError('');setNotice('')
    try {
      const t=await api<{id:string}>('/tasks','POST',{source_id:saved.id,...(saved.mode==='lookup'?{identifier}:{})})
      setNotice('任务已提交：'+t.id+'，请在后台任务中心查看。')
    }catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <Page title={saved?'配置来源':'新建来源'} caption="仅使用已审核插件和服务器批准的来源" action={<button onClick={close}>{t("返回")}</button>}>
    <form className="panel form" onSubmit={e=>{e.preventDefault();void save()}}>
      <label>{t("来源名称")}<input required maxLength={250} value={form.name} onChange={e=>change({name:e.target.value})}/></label>
      <label>{t("来源插件")}<select value={form.plugin_id} onChange={e=>{const p=providers.find(x=>x.manifest.id===e.target.value);change({plugin_id:e.target.value,mode:p?.capabilities.modes[0]??'full',fields:p?.manifest.id==='javarchive.tvmaze'?[...p.capabilities.fields]:[],enabled:false,authorized:false,authorization_note:'',min_interval_seconds:p?.manifest.id==='javarchive.tvmaze'?15:p?.capabilities.offline===false?Math.max(60,form.min_interval_seconds):form.min_interval_seconds});setConfig(JSON.stringify(p?.feed_aliases?.length?{feed:p.feed_aliases[0]}:{},null,2))}}>
        {!provider&&<option value={form.plugin_id}>{t("当前插件不可用")}</option>}{providers.map(p=><option key={p.manifest.id} value={p.manifest.id}>{p.manifest.name}</option>)}</select></label>
      <label>{t("采集模式")}<select value={form.mode} onChange={e=>change({mode:e.target.value})}>{provider?.capabilities.modes.map(m=><option key={m} value={m}>{modeNames[m]??m}</option>)}</select></label>
      <fieldset><legend>{t("字段选择")}</legend><p>{t("编号、命名空间和名称必选；其他字段按插件支持范围配置。")}</p>
      {provider?.capabilities.fields.map(field=><label key={field} className="inline"><input type="checkbox" disabled={tv&&field==="source_reference"} checked={form.fields.includes(field)} onChange={e=>change({fields:e.target.checked?[...form.fields,field]:form.fields.filter(x=>x!==field)})}/>{fieldNames[field]??field}</label>)}</fieldset>
      <label>{t("来源优先级（0–100，越大越高）")}<input type="number" min={0} max={100} step={1} required value={form.priority} onChange={e=>change({priority:Number(e.target.value)})}/></label>
      <label>{t("合并策略")}<select value={form.merge_policy} onChange={e=>change({merge_policy:e.target.value as ProfileInput['merge_policy']})}><option value="fill_only">{t("仅补全（推荐）")}</option><option value="priority">{t("按优先级更新")}</option></select></label>
      <small>{t("两种策略均保护锁定字段；优先级按字段上次写入时记录的值比较，不自动回溯更新。")}</small>
      <label>{t("来源最小执行间隔（秒）")}<input type="number" min={!tv&&provider?.capabilities.offline===false?60:15} max={86400} required value={form.min_interval_seconds} onChange={e=>change({min_interval_seconds:Number(e.target.value)})}/></label>
      <label>{t("插件参数 JSON（不要填写密钥）")}<textarea value={config} onChange={e=>{setConfig(e.target.value);setDirty(true);setResult(null)}}/></label>
      {provider?.feed_aliases?.length? <p>服务器已登记来源代号：{provider.feed_aliases.join('、')}。配置示例：<code>{JSON.stringify({feed:provider.feed_aliases[0]})}</code>{t("；不可填写任意网址。")}</p>:null}
      {provider&&<details><summary>{t("参数规范")}</summary><pre>{JSON.stringify(provider.config_schema,null,2)}</pre></details>}
      <label className="inline"><input type="checkbox" checked={form.authorized} onChange={e=>change({authorized:e.target.checked,...(!e.target.checked?{enabled:false}:{})})}/>{t("确认有权使用该来源资料")}</label>
      <label>{t("授权说明")}<input maxLength={500} value={form.authorization_note} onChange={e=>change({authorization_note:e.target.value})}/></label>
      <label className="inline"><input type="checkbox" checked={form.enabled} disabled={!form.authorized} onChange={e=>change({enabled:e.target.checked})}/>{t("启用来源")}</label>
      <button className="primary" disabled={busy||!provider}>{t("保存配置")}</button>
    </form>
    {saved&&<SchedulePanel key={saved.id} sourceId={saved.id} mode={saved.mode} sourceEnabled={saved.enabled} dirty={dirty} minInterval={saved.min_interval_seconds}/>}
    <div className="panel form"><h2>{t("连接验证与数据预览")}</h2><p>{t("在线来源预览将发起受限 HTTPS 请求；离线来源仅为本地试运行。启用来源及插件、保存配置后可预览。")}</p>
      {tv&&<p>输入剧名预览，再选择一个编号提交。数字片名请加 ? 前缀。查询会发送至 <a href="https://www.tvmaze.com/api" rel="noreferrer" target="_blank">TVmaze · CC BY-SA</a>。重新提交同一编号可更新资料。</p>}
      {saved?.last_collection_at&&<small>上次入库检查 · {new Date(saved.last_collection_at).toLocaleString()}</small>}
      {saved?.mode==='lookup'&&<label>{t("指定编号")}<input maxLength={160} value={identifier} onChange={e=>{setIdentifier(e.target.value);setResult(null)}}/></label>}
      <div className="toolbar"><button disabled={busy||dirty||!saved?.enabled||(saved.mode==='lookup'&&!identifier.trim())} onClick={preview}>{t("测试并预览")}</button>
      <button className="primary" disabled={busy||dirty||(tv&&!/^[1-9]\d{0,8}$/.test(identifier))||!saved?.enabled||(saved.mode==='lookup'&&!identifier.trim())} onClick={enqueue}>{t("提交后台导入")}</button></div>
      {saved?.mode==='incremental'&&<small>最近读取的已保存游标：{saved.sync_cursor??'尚未同步'}；预览不推进游标，配置变化后可能重新同步。</small>}
      {saved?.last_preview_at&&<small>最近预览：{new Date(saved.last_preview_at).toLocaleString()} · {saved.last_status}</small>}
      {notice&&<p role="status">{notice}</p>}{error&&<p role="alert" className="error">{error}</p>}
      {result&&<><p>返回 {result.produced} 条资料</p>{tv?result.works.map(row=><article key={String(row.identifier)}>
        <h3>{String(row.title)} · {String(row.release_date??'—')}</h3>
        <p>{String(row.description??'')}</p>
        <button disabled={busy} aria-pressed={identifier===row.identifier} onClick={()=>setIdentifier(String(row.identifier))}>
          {identifier===row.identifier?'已选':'选择'} #{String(row.identifier)}
        </button>
      </article>):<pre>{JSON.stringify(result.works,null,2)}</pre>}</>}
    </div>
  </Page>
}
