import { useT } from '../i18n'
import { useState } from 'react'
import { api, errorText } from '../api'
import { useData } from '../hooks'
import { State } from '../components'

type Schedule={source_id:string;enabled:boolean;interval_seconds:number;next_run_at:string|null;last_dispatch_at:string|null;last_status:string|null}
const statuses:Record<string,string>={queued:'已入队',active_task:'已有活动任务，跳过',source_unavailable:'来源不可用'}
export function SchedulePanel({sourceId,mode,sourceEnabled,dirty,minInterval}:{sourceId:string;mode:string;sourceEnabled:boolean;dirty:boolean;minInterval:number}) {
  const t=useT()
  const [revision,refresh]=useState(0)
  const state=useData<Schedule>('/schedules/'+sourceId,revision)
  return <div className="panel form"><div className="toolbar"><h2>{t("定时自动更新")}</h2><button onClick={()=>refresh(n=>n+1)}>{t("刷新状态")}</button></div>
    <State loading={state.loading} error={state.error}>
      {state.data&&<ScheduleEditor key={sourceId+':'+revision} initial={state.data} mode={mode} sourceEnabled={sourceEnabled} dirty={dirty} minInterval={minInterval}/>}
    </State></div>
}
function ScheduleEditor({initial,mode,sourceEnabled,dirty,minInterval}:{initial:Schedule;mode:string;sourceEnabled:boolean;dirty:boolean;minInterval:number}) {
  const t=useT()
  const [saved,setSaved]=useState(initial)
  const [enabled,setEnabled]=useState(initial.enabled)
  const [seconds,setSeconds]=useState(initial.interval_seconds)
  const [busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('')
  const allowed=sourceEnabled&&!dirty&&['full','incremental'].includes(mode)
  async function save(){
    setBusy(true);setError('');setNotice('')
    try{
      const s=await api<Schedule>('/schedules/'+saved.source_id,'PUT',{enabled,interval_seconds:seconds})
      setSaved(s);setEnabled(s.enabled);setSeconds(s.interval_seconds);setNotice(t('计划已保存'))
    }catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <form className="form" onSubmit={e=>{e.preventDefault();void save()}}>
    <p>{t("固定时间间隔，从保存或上次调度起计算；不是每天指定时刻。定时任务仅支持全量样本及增量模式。首次启用将在一个间隔后运行。")}</p>
    <label className="inline"><input type="checkbox" checked={enabled} disabled={busy||(!allowed&&!enabled)} onChange={e=>setEnabled(e.target.checked)}/>{t("启用定时更新")}</label>
    <div className="toolbar">{[[3600,'每小时'],[86400,'每天'],[604800,'每周']].map(([value,label])=><button type="button" key={value} disabled={busy} onClick={()=>setSeconds(Number(value))}>{t(String(label))}</button>)}</div>
    <label>{t("执行间隔（秒，60–604800）")}<input type="number" required min={60} max={604800} step={1} value={seconds} onChange={e=>setSeconds(Number(e.target.value))}/></label>
    <small>{t('来源最小间隔：{n} 秒。已有活动任务时跳过本次调度。关闭计划不撤销已经入队的任务；停用来源会阻止其后续执行。',{n:minInterval})}</small>
    {!allowed&&<small>{t("启用计划前，请保存并启用支持全量或增量的来源。")}</small>}
    <button className="primary" disabled={busy||(enabled&&(!allowed||seconds<minInterval))}>{t("保存定时配置")}</button>
    <dl><dt>{t("当前计划")}</dt><dd>{t(saved.enabled?'已启用':'已停用')}</dd><dt>{t("下次调度")}</dt><dd>{saved.next_run_at?new Date(saved.next_run_at).toLocaleString():'—'}</dd><dt>{t("最近调度")}</dt><dd>{saved.last_dispatch_at?new Date(saved.last_dispatch_at).toLocaleString():'—'} {saved.last_status?t(statuses[saved.last_status]??saved.last_status):''}</dd></dl>
    {notice&&<p role="status">{notice}</p>}{error&&<p className="error" role="alert">{error}</p>}
  </form>
}
