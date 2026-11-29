import { useT } from '../i18n'
import { useState } from 'react'
import { api, errorText, query } from '../api'
import type { Work } from '../api'
import { useData } from '../hooks'
import { Page, Pager, State } from '../components'

const fields:Record<string,string>={title:'作品名称',release_date:'发行日期',duration_minutes:'时长',description:'说明',source_reference:'来源记录'}
const origins:Record<string,string>={legacy:'历史资料',manual:'手动录入',provider:'来源插件',review:'人工审核'}
const reasons:Record<string,string>={locked:'字段已锁定',fill_only:'仅补全策略',priority:'来源优先级不足或相同'}
type Field={field:string;origin:string;locked:boolean;source_profile_id:string|null;task_id:string|null;priority:number|null}
type Conflict={id:string;work_id:string;field:string;source_profile_id:string;source_name:string;task_id:string;current_value:string|number|null;proposed_value:string|number;reason:string;status:string;created_at:string}
function SourceName({id}:{id:string}) {
  const state=useData<{name:string}>('/source-profiles/'+id)
  return <span>{state.data?.name??id}</span>
}
export function ProvenancePanel({workId,archived}:{workId:string;archived:boolean}) {
  const t=useT()
  const [rev,refresh]=useState(0),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const state=useData<Field[]>('/works/'+workId+'/provenance',rev)
  async function toggle(field:Field) {
    if(field.locked&&!window.confirm('解锁后，允许符合合并策略的来源更新此字段。继续？'))return
    setBusy(true);setError('')
    try{await api('/works/'+workId+'/provenance/'+field.field,'PUT',{locked:!field.locked});refresh(n=>n+1)}
    catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <div className="panel"><h2>{t("字段来源与保护")}</h2><p>{t("手动修改的字段自动锁定。未追踪的旧资料默认保护已有值。")}</p>
    <State loading={state.loading} error={state.error}>{state.data?.map(field=><div key={field.field} className="refrow">
      <div><strong>{t(fields[field.field]??field.field)}</strong><p>{origins[field.origin]??field.origin}{field.source_profile_id&&<> · <SourceName id={field.source_profile_id}/></>}{field.priority!==null&&' · 写入时优先级 '+field.priority}</p>
      {field.task_id&&<small>任务 {field.task_id}</small>}</div>
      <button disabled={archived||busy} onClick={()=>toggle(field)}>{field.locked?'已锁定 · 解锁':'未锁定 · 锁定'}</button></div>)}</State>
    {error&&<p role="alert" className="error">{error}</p>}
  </div>
}
function WorkName({id}:{id:string}) {
  const state=useData<Work>('/works/'+id)
  return <strong>{state.data?state.data.identifier+' · '+state.data.title:id}</strong>
}
export function Review() {
  const t=useT()
  const [status,setStatus]=useState('pending'),[page,setPage]=useState(0),[rev,refresh]=useState(0)
  const [busy,setBusy]=useState(false),[error,setError]=useState('')
  const [field,setField]=useState(''),[source,setSource]=useState(''),[chosen,setChosen]=useState<string[]>([]),[notice,setNotice]=useState('')
  const sources=useData<{id:string;name:string}[]>('/source-profiles?limit=100')
  const size=20
  const state=useData<Conflict[]>('/merge-conflicts'+query({status,limit:size,offset:page*size,...(field?{field}:{}),...(source?{source_id:source}:{})}),rev)
  const selected=chosen.filter(id=>state.data?.some(c=>c.id===id&&c.status==='pending'))
  async function bulk(decision:'accept'|'reject'){
    if(!selected.length||!window.confirm('批量'+(decision==='accept'?'接受并锁定':'拒绝')+'当前选中的 '+selected.length+' 条建议？'))return
    setBusy(true);setError('');setNotice('')
    try{const r=await api<{results:{id:string;ok:boolean;error?:string}[]}>('/merge-conflicts/bulk-resolve','POST',{ids:selected,decision});const failed=r.results.filter(x=>!x.ok);setNotice('成功 '+(r.results.length-failed.length)+' 条，失败 '+failed.length+' 条');if(failed.length)setError(failed.map(x=>x.id+': '+x.error).join('；'));setChosen([]);setPage(0);refresh(n=>n+1)}catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  async function decide(c:Conflict,decision:'accept'|'reject') {
    if(!window.confirm(decision==='accept'?'采用建议值并锁定字段？':'拒绝此建议，保留当前值？'))return
    setBusy(true);setError('')
    try{await api('/merge-conflicts/'+c.id+'/resolve','POST',{decision});setPage(0);refresh(n=>n+1)}
    catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <Page title="数据冲突审核" caption="检查不同来源的字段差异。接受建议将更新并锁定字段；过期建议不能覆盖后续编辑。" action={<button onClick={()=>refresh(n=>n+1)}>{t("刷新")}</button>}>
    <div className="toolbar"><label>{t("状态")} <select value={status} onChange={e=>{setStatus(e.target.value);setPage(0);setChosen([])}}><option value="pending">{t("待审核")}</option><option value="accepted">{t("已接受")}</option><option value="rejected">{t("已拒绝")}</option></select></label><label>{t("字段")} <select value={field} onChange={e=>{setField(e.target.value);setPage(0);setChosen([])}}><option value="">{t("全部")}</option>{Object.entries(fields).map(([k,v])=><option key={k} value={k}>{t(v)}</option>)}</select></label><label>{t("来源")} <select value={source} onChange={e=>{setSource(e.target.value);setPage(0);setChosen([])}}><option value="">{t("全部")}</option>{sources.data?.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label></div>
    {status==='pending'&&<div className="toolbar"><button disabled={busy||!state.data?.length} onClick={()=>setChosen(state.data?.map(c=>c.id)??[])}>{t("选择本页")}</button><button onClick={()=>setChosen([])}>{t("清除")}</button><button disabled={busy||!selected.length} onClick={()=>bulk('accept')}>批量接受 ({selected.length})</button><button disabled={busy||!selected.length} onClick={()=>bulk('reject')}>批量拒绝 ({selected.length})</button></div>}
    {notice&&<p role="status">{notice}</p>}
    {error&&<p role="alert" className="error">{error}</p>}
    <State loading={state.loading} error={state.error} empty={state.data?.length===0}>{state.data?.map(c=><div className="panel" key={c.id}>
      {c.status==='pending'&&<label><input type="checkbox" checked={selected.includes(c.id)} onChange={e=>setChosen(old=>e.target.checked?[...old,c.id]:old.filter(id=>id!==c.id))}/> {t("选择")} </label>}<WorkName id={c.work_id}/><p>{t(fields[c.field]??c.field)} · {reasons[c.reason]??c.reason} · {c.source_name}</p>
      <dl><dt>{t("记录时原值")}</dt><dd className="preserve">{c.current_value??'（空）'}</dd><dt>{t("建议值")}</dt><dd className="preserve">{c.proposed_value}</dd><dt>{t("任务")}</dt><dd>{c.task_id}</dd></dl>
      <small>{new Date(c.created_at).toLocaleString()}</small>
      {c.status==='pending'&&<div className="toolbar"><button className="primary" disabled={busy} onClick={()=>decide(c,'accept')}>{t("接受并锁定")}</button><button disabled={busy} onClick={()=>decide(c,'reject')}>{t("拒绝建议")}</button></div>}
    </div>)}</State><Pager page={page} size={size} count={state.data?.length??0} setPage={p=>{setPage(p);setChosen([])}}/>
  </Page>
}
