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
  const [rev,refresh]=useState(0),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const state=useData<Field[]>('/works/'+workId+'/provenance',rev)
  async function toggle(field:Field) {
    if(field.locked&&!window.confirm('解锁后，允许符合合并策略的来源更新此字段。继续？'))return
    setBusy(true);setError('')
    try{await api('/works/'+workId+'/provenance/'+field.field,'PUT',{locked:!field.locked});refresh(n=>n+1)}
    catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <div className="panel"><h2>字段来源与保护</h2><p>手动修改的字段自动锁定。未追踪的旧资料默认保护已有值。</p>
    <State loading={state.loading} error={state.error}>{state.data?.map(field=><div key={field.field} className="refrow">
      <div><strong>{fields[field.field]??field.field}</strong><p>{origins[field.origin]??field.origin}{field.source_profile_id&&<> · <SourceName id={field.source_profile_id}/></>}{field.priority!==null&&' · 写入时优先级 '+field.priority}</p>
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
  const [status,setStatus]=useState('pending'),[page,setPage]=useState(0),[rev,refresh]=useState(0)
  const [busy,setBusy]=useState(false),[error,setError]=useState('')
  const size=20
  const state=useData<Conflict[]>('/merge-conflicts'+query({status,limit:size,offset:page*size}),rev)
  async function decide(c:Conflict,decision:'accept'|'reject') {
    if(!window.confirm(decision==='accept'?'采用建议值并锁定字段？':'拒绝此建议，保留当前值？'))return
    setBusy(true);setError('')
    try{await api('/merge-conflicts/'+c.id+'/resolve','POST',{decision});setPage(0);refresh(n=>n+1)}
    catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <Page title="数据冲突审核" caption="检查不同来源的字段差异。接受建议将更新并锁定字段；过期建议不能覆盖后续编辑。" action={<button onClick={()=>refresh(n=>n+1)}>刷新</button>}>
    <div className="toolbar"><label>状态 <select value={status} onChange={e=>{setStatus(e.target.value);setPage(0)}}><option value="pending">待审核</option><option value="accepted">已接受</option><option value="rejected">已拒绝</option></select></label></div>
    {error&&<p role="alert" className="error">{error}</p>}
    <State loading={state.loading} error={state.error} empty={state.data?.length===0}>{state.data?.map(c=><div className="panel" key={c.id}>
      <WorkName id={c.work_id}/><p>{fields[c.field]??c.field} · {reasons[c.reason]??c.reason} · {c.source_name}</p>
      <dl><dt>记录时原值</dt><dd className="preserve">{c.current_value??'（空）'}</dd><dt>建议值</dt><dd className="preserve">{c.proposed_value}</dd><dt>任务</dt><dd>{c.task_id}</dd></dl>
      <small>{new Date(c.created_at).toLocaleString()}</small>
      {c.status==='pending'&&<div className="toolbar"><button className="primary" disabled={busy} onClick={()=>decide(c,'accept')}>接受并锁定</button><button disabled={busy} onClick={()=>decide(c,'reject')}>拒绝建议</button></div>}
    </div>)}</State><Pager page={page} size={size} count={state.data?.length??0} setPage={setPage}/>
  </Page>
}
