import { useState, useEffect } from 'react'
import { api, errorText, query } from '../api'
import { useData } from '../hooks'
import { Page, Pager, State } from '../components'

type Task = {id:string;source_id:string;source_name:string;identifier:string|null;
  trigger:'manual'|'scheduled';status:'pending'|'running'|'succeeded'|'failed';attempts:number;available_at:string;
  produced:number;created:number;updated:number;conflicts:number;skipped:number;error:string|null;created_at:string;
  started_at:string|null;finished_at:string|null}
const labels = {pending:'排队中',running:'执行中',succeeded:'已完成',failed:'失败'}
export function Tasks() {
  const [page,setPage]=useState(0),[status,setStatus]=useState(''),[rev,refresh]=useState(0)
  const [selected,setSelected]=useState<string|null>(null)
  const size=30
  useEffect(()=>{const id=window.setInterval(()=>refresh(n=>n+1),5000);return()=>window.clearInterval(id)},[])
  const data=useData<Task[]>('/tasks'+query({limit:size,offset:page*size,...(status?{status}:{})}),rev)
  return <Page title="后台任务中心" caption="任务由独立 Worker 执行，关闭网页不会中止已提交任务。仅支持离线资料来源。" action={<button onClick={()=>refresh(n=>n+1)}>刷新</button>}>
    <div className="toolbar"><label>状态 <select value={status} onChange={e=>{setStatus(e.target.value);setPage(0);setSelected(null)}}><option value="">全部</option>{Object.entries(labels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label></div>
    <State loading={data.loading&&!data.data} error={data.error} empty={data.data?.length===0}>
      {data.data?.map(t=><div className="panel" key={t.id}><div className="toolbar"><strong>{t.source_name}</strong><span className="chip">{labels[t.status]}</span><small>{t.trigger==='scheduled'?'定时触发':'手动触发'}</small><button onClick={()=>setSelected(selected===t.id?null:t.id)}>{selected===t.id?'收起':'详情'}</button></div>
      <p>输出 {t.produced} · 新增 {t.created} · 更新 {t.updated} · 新冲突 {t.conflicts} · 跳过 {t.skipped} · 领取次数 {t.attempts}</p>
      <small>提交：{new Date(t.created_at).toLocaleString()}{t.status==='pending'?' · 最早运行 '+new Date(t.available_at).toLocaleString():''}</small>
      {t.error&&<p className="error" role="alert">{t.error}</p>}
      {selected===t.id&&<dl><dt>任务 ID</dt><dd className="mono">{t.id}</dd><dt>指定编号</dt><dd>{t.identifier??'—'}</dd><dt>开始</dt><dd>{t.started_at?new Date(t.started_at).toLocaleString():'—'}</dd><dt>结束</dt><dd>{t.finished_at?new Date(t.finished_at).toLocaleString():'—'}</dd></dl>}</div>)}
    </State><Pager page={page} size={size} count={data.data?.length??0} setPage={setPage}/>
  </Page>
}
