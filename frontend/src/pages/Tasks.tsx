import { useT } from '../i18n'
import { useState, useEffect } from 'react'
import { api, errorText, query } from '../api'
import { useData } from '../hooks'
import { Page, Pager, State } from '../components'

type Task = {id:string;source_id:string;source_name:string;identifier:string|null;
  trigger:'manual'|'scheduled';status:'pending'|'running'|'succeeded'|'failed'|'cancelled';attempts:number;available_at:string;
  produced:number;created:number;updated:number;conflicts:number;skipped:number;error:string|null;error_code:string|null;retry_of:string|null;created_at:string;
  started_at:string|null;finished_at:string|null}
const labels = {pending:'排队中',running:'执行中',succeeded:'已完成',failed:'失败',cancelled:'已取消'}
export function Tasks() {
  const tr=useT()
  const [page,setPage]=useState(0),[status,setStatus]=useState(''),[rev,refresh]=useState(0)
  const [selected,setSelected]=useState<string|null>(null)
  const [busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('')
  const size=30
  useEffect(()=>{const id=window.setInterval(()=>refresh(n=>n+1),5000);return()=>window.clearInterval(id)},[])
  const data=useData<Task[]>('/tasks'+query({limit:size,offset:page*size,...(status?{status}:{})}),rev)
  async function action(t:Task,kind:'cancel'|'retry'){
    if(!window.confirm(tr(kind==='cancel'?'取消此任务？不会关闭定时计划。':'使用当前来源配置重新提交任务？')))return
    setBusy(true);setError('');setNotice('')
    try{const result=await api<Task>('/tasks/'+t.id+'/'+kind,'POST',{});setNotice(kind==='cancel'?tr('任务已取消'):'已提交新任务 '+result.id);refresh(n=>n+1)}
    catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <Page title="后台任务中心" caption="任务由独立 Worker 执行，关闭网页不会中止已提交任务。支持离线插件与服务器批准的授权 JSON 来源。" action={<button onClick={()=>refresh(n=>n+1)}>{tr("刷新")}</button>}>
    <div className="toolbar"><label>{tr("状态")} <select value={status} onChange={e=>{setStatus(e.target.value);setPage(0);setSelected(null)}}><option value="">{tr("全部")}</option>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{tr(v)}</option>)}</select></label></div>
    {error&&<p role="alert" className="error">{error}</p>}{notice&&<p role="status">{notice}</p>}
    <State loading={data.loading&&!data.data} error={data.error} empty={data.data?.length===0}>
      {data.data?.map(t=><div className="panel" key={t.id}><div className="toolbar"><strong>{t.source_name}</strong><span className="chip">{tr(labels[t.status])}</span><small>{tr(t.trigger==='scheduled'?'定时触发':'手动触发')}</small><button onClick={()=>setSelected(selected===t.id?null:t.id)}>{tr(selected===t.id?'收起':'详情')}</button></div>
      <p>{tr('输出 {produced} · 新增 {created} · 更新 {updated} · 新冲突 {conflicts} · 跳过 {skipped} · 领取次数 {attempts}',{produced:t.produced,created:t.created,updated:t.updated,conflicts:t.conflicts,skipped:t.skipped,attempts:t.attempts})}</p>
      <small>{tr('提交')}：{new Date(t.created_at).toLocaleString()}{t.status==='pending'?' · '+tr('最早运行')+' '+new Date(t.available_at).toLocaleString():''}</small>
      {t.error&&<p className="error" role="alert">{t.error_code} · {t.error}</p>}
      <div className="toolbar">{(t.status==='pending'||t.status==='running')&&<button disabled={busy} onClick={()=>action(t,'cancel')}>{tr("尝试取消")}</button>}{(t.status==='failed'||t.status==='cancelled')&&<button disabled={busy} onClick={()=>action(t,'retry')}>{tr("重新提交")}</button>}</div>
      {selected===t.id&&<><dl><dt>{tr("任务 ID")}</dt><dd className="mono">{t.id}</dd><dt>{tr("指定编号")}</dt><dd>{t.identifier??'—'}</dd><dt>{tr("开始")}</dt><dd>{t.started_at?new Date(t.started_at).toLocaleString():'—'}</dd><dt>{tr("结束")}</dt><dd>{t.finished_at?new Date(t.finished_at).toLocaleString():'—'}</dd><dt>{tr("原任务")}</dt><dd>{t.retry_of??'—'}</dd></dl><TaskLog id={t.id} revision={rev}/></>}</div>)}
    </State><Pager page={page} size={size} count={data.data?.length??0} setPage={setPage}/>
  </Page>
}


type EventRow={id:string;event:string;attempt:number;message:string;created_at:string}
const eventLabels:Record<string,string>={queued:'已入队',claimed:'领取',reclaimed:'恢复领取',deferred:'等待间隔',retry_scheduled:'等待重试',failed:'失败',succeeded:'成功',cancelled:'取消'}
function TaskLog({id,revision}:{id:string;revision:number}){
  const tr=useT()
  const [page,setPage]=useState(0)
  const size=30
  const state=useData<EventRow[]>('/tasks/'+id+'/events'+query({limit:size,offset:page*size}),revision)
  return <div><h3>{tr("执行日志")}</h3><State loading={state.loading} error={state.error} empty={state.data?.length===0}>
    {state.data?.map(e=><p key={e.id}>{new Date(e.created_at).toLocaleString()} · {tr(eventLabels[e.event]??e.event)} · {tr('第 {attempt} 次',{attempt:e.attempt})} · {e.message}</p>)}
  </State><Pager page={page} size={size} count={state.data?.length??0} setPage={setPage}/></div>
}
