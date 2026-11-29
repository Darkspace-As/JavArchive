import { useT } from '../i18n'
import { useEffect, useState } from 'react'
import { api, errorText, kinds, query } from '../api'
import type { Kind, Ref, Work } from '../api'
import { useData } from '../hooks'
import { State } from '../components'

export type SearchFilters = {
  q:string;mode:'substring'|'fulltext'|'fuzzy';namespace:string;identifier:string;
  people_id:string|null;tag_id:string|null;studio_id:string|null;publisher_id:string|null;
  series_id:string|null;source_id:string|null;date_from:string|null;date_to:string|null;
  duration_min:number|null;duration_max:number|null;include_archived:boolean;
  missing:string|null;sort:string
}
export const initialFilters:SearchFilters={q:'',mode:'substring',namespace:'',identifier:'',
  people_id:null,tag_id:null,studio_id:null,publisher_id:null,series_id:null,source_id:null,
  date_from:null,date_to:null,duration_min:null,duration_max:null,include_archived:false,
  missing:null,sort:'release_desc'}
type Saved={name:string;filters:SearchFilters}
const savedKey='javarchive-saved-search-v1', historyKey='javarchive-search-history-v1'
function read<T>(key:string):T[]{
  try{const value:unknown=JSON.parse(localStorage.getItem(key)??'[]');return Array.isArray(value)?value as T[]:[]}catch{return []}
}
function store(key:string,value:unknown){try{localStorage.setItem(key,JSON.stringify(value));return true}catch{return false}}
const refs:[Kind,keyof SearchFilters][]=[['people','people_id'],['tags','tag_id'],['studios','studio_id'],['publishers','publisher_id'],['series','series_id'],['sources','source_id']]
const sorts:Record<string,string>={relevance:'相关性',release_desc:'发行日期（新到旧）',release_asc:'发行日期（旧到新）',title:'标题',updated_desc:'最近更新',created_desc:'最近收录',id:'稳定编号顺序'}
const missingFields:Record<string,string>={release_date:'发行日期',duration_minutes:'时长',description:'说明',source_reference:'来源记录'}

function RefPicker({kind,value,change}:{kind:Kind;value:string|null;change:(v:string|null)=>void}){
  const t=useT()
  const [q,setQ]=useState('')
  const state=useData<Ref[]>('/references/'+kind+query({q,limit:100}))
  return <fieldset><legend>{t(kinds[kind])}</legend><div className="toolbar">
    <input aria-label={t('搜索')+' '+t(kinds[kind])} maxLength={250} placeholder={t("查找字典")} value={q} onChange={e=>setQ(e.target.value)}/>
    <select aria-label={t(kinds[kind])} value={value??''} onChange={e=>change(e.target.value||null)}>
      <option value="">{t("不限")}</option>{value&&!state.data?.some(r=>r.id===value)&&<option value={value}>{value}</option>}
      {state.data?.map(r=><option key={r.id} value={r.id}>{r.name}</option>)}</select></div>
    {state.error&&<small className="error">{state.error}</small>}<small>{t("最多显示 100 条；搜索可缩小范围。")}</small>
  </fieldset>
}
function Calendar({choose}:{choose:(date:string)=>void}){
  const t=useT()
  const [month,setMonth]=useState(()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')})
  const [y,m]=month.split('-').map(Number)
  const valid=Number.isInteger(y)&&Number.isInteger(m)&&y>=1&&y<=9999&&m>=1&&m<=12
  const last=valid?(m===2?(y%4===0&&(y%100!==0||y%400===0)?29:28):[4,6,9,11].includes(m)?30:31):31
  const start=valid?month+'-01':'2025-01-01',end=valid?month+'-'+String(last).padStart(2,'0'):'2025-01-31'
  const state=useData<{date:string;count:number}[]>('/search/calendar'+query({start,end}))
  return <div className="panel"><h2>{t("发行日历")}</h2><label>{t("月份")} <input type="month" value={month} onChange={e=>{if(e.target.value)setMonth(e.target.value)}}/></label>
    <p>{t("只显示数据库中已有发行日期的未归档资料，点击日期应用筛选。")}</p>
    {valid&&<State loading={state.loading} error={state.error} empty={state.data?.length===0}><div className="workgrid">{state.data?.map(d=><button key={d.date} className="workcard" onClick={()=>choose(d.date)}><strong>{d.date}</strong><small>{d.count} 条</small></button>)}</div></State>}
  </div>
}
export function useSearch(filters:SearchFilters, extra:Record<string,string>,page:number,size:number,revision:number){
  const body=JSON.stringify({filters:{...filters,...extra},limit:size,offset:page*size})
  type Result={data:{total:number;works:Work[]}|null;error:string;loading:boolean}
  const empty:Result={data:null,error:'',loading:true}
  const [state,setState]=useState<{body:string;revision:number;result:Result}>({body,revision,result:empty})
  useEffect(()=>{const controller=new AbortController();let active=true;const update=(result:Result)=>{if(active)setState({body,revision,result})};update({data:null,error:'',loading:true})
    api<{total:number;works:Work[]}>('/search/works','POST',JSON.parse(body),false,controller.signal).then(data=>{update({data,error:'',loading:false})}).catch(e=>{update({data:null,error:errorText(e),loading:false})})
    return()=>{active=false;controller.abort()}
  },[body,revision])
  return state.body===body&&state.revision===revision?state.result:empty
}
export function AdvancedSearch({draft,change,apply}:{draft:SearchFilters;change:(f:SearchFilters)=>void;apply:(f:SearchFilters)=>void}){
  const t=useT()
  const [open,setOpen]=useState(false),[calendar,setCalendar]=useState(false)
  const [saved,setSaved]=useState<Saved[]>(()=>read<Saved>(savedKey))
  const [history,setHistory]=useState<SearchFilters[]>(()=>read<SearchFilters>(historyKey))
  const [remember,setRemember]=useState(false),[name,setName]=useState(''),[notice,setNotice]=useState('')
  const [suggest,setSuggest]=useState(false)
  const suggestions=useData<{id:string;title:string;identifier:string}[]>('/search/suggestions'+query({q:suggest&&draft.q.trim().length>=2?draft.q:'  '}))
  function patch<K extends keyof SearchFilters>(key:K,value:SearchFilters[K]){change({...draft,[key]:value})}
  function submit(f:SearchFilters){
    apply(f)
    if(remember){
      const next=[f,...history.filter(h=>JSON.stringify(h)!==JSON.stringify(f))].slice(0,20)
      if(store(historyKey,next))setHistory(next);else setNotice('无法保存本机搜索历史')
    }
  }
  function save(){
    if(!name.trim())return
    const next=[{name:name.trim(),filters:draft},...saved.filter(s=>s.name!==name.trim())].slice(0,20)
    if(store(savedKey,next)){setSaved(next);setName('');setNotice('筛选已保存在本机浏览器')}else setNotice('无法保存筛选')
  }
  return <><form className="panel form" onSubmit={e=>{e.preventDefault();submit(draft)}}>
    <div className="toolbar"><input aria-label={t("搜索作品")} placeholder={t("名称、编号、人员、标签或说明")} maxLength={250} value={draft.q} onChange={e=>{patch('q',e.target.value);setSuggest(false)}}/>
      <button className="primary">{t("搜索")}</button><button type="button" disabled={draft.q.trim().length<2} onClick={()=>setSuggest(!suggest)}>{t("搜索建议")}</button><button type="button" onClick={()=>setOpen(!open)}>{t(open?'收起筛选':'高级筛选')}</button><button type="button" onClick={()=>setCalendar(!calendar)}>{t("发行日历")}</button></div>
    {suggest&&<State loading={suggestions.loading} error={suggestions.error} empty={suggestions.data?.length===0}>{suggestions.data?.map(s=><button key={s.id} type="button" onClick={()=>{const f={...draft,q:s.identifier,sort:'relevance'};change(f);apply(f);setSuggest(false)}}>{s.identifier} · {s.title}</button>)}</State>}
    <div className="toolbar"><label>{t("排序")} <select value={draft.sort} onChange={e=>{const f={...draft,sort:e.target.value};change(f);apply(f)}}>{Object.entries(sorts).map(([k,v])=><option key={k} value={k}>{t(v)}</option>)}</select></label>
      <label className="inline"><input type="checkbox" checked={draft.include_archived} onChange={e=>patch('include_archived',e.target.checked)}/>{t("含归档")}</label>
      <button type="button" onClick={()=>{change(initialFilters);apply(initialFilters)}}>{t("重置")}</button></div>
    {open&&<>
      <label>{t("搜索模式")}<select value={draft.mode} onChange={e=>patch('mode',e.target.value as SearchFilters['mode'])}><option value="substring">{t("子串搜索（适合中日文）")}</option><option value="fulltext">{t("全文词项搜索")}</option><option value="fuzzy">{t("模糊搜索（PostgreSQL）")}</option></select></label>
      <label>{t("命名空间（精确）")}<input maxLength={80} value={draft.namespace} onChange={e=>patch('namespace',e.target.value)}/></label>
      <label>{t("编号（精确）")}<input maxLength={160} value={draft.identifier} onChange={e=>patch('identifier',e.target.value)}/></label>
      {refs.map(([kind,key])=><RefPicker key={kind} kind={kind} value={draft[key] as string|null} change={v=>patch(key,v)}/>)}
      <label>{t("发行日期起")}<input type="date" value={draft.date_from??''} onChange={e=>patch('date_from',e.target.value||null)}/></label>
      <label>{t("发行日期止")}<input type="date" value={draft.date_to??''} onChange={e=>patch('date_to',e.target.value||null)}/></label>
      <label>{t("最短时长")}<input type="number" min={1} max={100000} value={draft.duration_min??''} onChange={e=>patch('duration_min',e.target.value?Number(e.target.value):null)}/></label>
      <label>{t("最长时长")}<input type="number" min={1} max={100000} value={draft.duration_max??''} onChange={e=>patch('duration_max',e.target.value?Number(e.target.value):null)}/></label>
      <label>{t("缺失字段")}<select value={draft.missing??''} onChange={e=>patch('missing',e.target.value||null)}><option value="">{t("不限")}</option>{Object.entries(missingFields).map(([k,v])=><option key={k} value={k}>{t(v)}</option>)}</select></label>
      <button className="primary">{t("应用组合筛选")}</button>
    </>}
    <details><summary>{t("本机筛选收藏与搜索历史")}</summary><p>{t("仅存当前浏览器，不同步；同一设备使用者可能看到这些内容。历史默认不记录。")}</p>
      <label className="inline"><input type="checkbox" checked={remember} onChange={e=>setRemember(e.target.checked)}/>{t("记录本次会话后续搜索")}</label>
      <div className="toolbar"><input aria-label={t("筛选名称")} maxLength={60} value={name} onChange={e=>setName(e.target.value)} placeholder={t("筛选名称")}/><button type="button" disabled={!name.trim()} onClick={save}>{t("保存当前条件")}</button></div>
      {saved.map((s,i)=><div className="toolbar" key={i}><button type="button" onClick={()=>{change(s.filters);apply(s.filters)}}>{s.name}</button><button type="button" onClick={()=>{const next=saved.filter((_,n)=>n!==i);if(store(savedKey,next))setSaved(next);else setNotice('无法删除')}}>{t("删除")}</button></div>)}
      {history.map((h,i)=><button type="button" key={i} onClick={()=>{change(h);apply(h)}}>{h.q||h.identifier||h.namespace||'组合筛选'}</button>)}
      <div className="toolbar"><button type="button" onClick={()=>{if(store(historyKey,[]))setHistory([]);else setNotice('无法清除历史')}}>{t("清除历史")}</button><button type="button" onClick={()=>{if(store(savedKey,[]))setSaved([]);else setNotice('无法清除收藏')}}>{t("清除筛选收藏")}</button></div>
      {notice&&<small role="status">{notice}</small>}
    </details>
  </form>{calendar&&<Calendar choose={day=>{const f={...draft,date_from:day,date_to:day,include_archived:false};change(f);submit(f)}}/>}</>
}
