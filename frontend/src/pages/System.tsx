import { useT } from '../i18n'
import { useState } from 'react'
import { api, errorText, query } from '../api'
import { useData } from '../hooks'
import { Page, Pager, State } from '../components'

type Service={status:'recent'|'stale'|'unknown';last_seen:string|null;age_seconds:number|null}
type Status={database:string;services:Record<string,Service>;tasks:Record<string,number>;active_sessions:number;secure_cookie:boolean;private_hosts_configured:boolean;plugin_boundary:string}
type BackupStatus={state:string;report:null|{checked_at:string;outcome:string;schedule_hours:number|null;count:number;verified_count:number;encrypted_count:number;total_bytes:number;latest:string|null}}
type EventRow={id:string;event:string;created_at:string}
const labels:Record<string,string>={login_success:'登录成功',login_failed:'登录失败',logout:'退出登录',sessions_revoked:'撤销全部会话'}
const serviceLabels:Record<string,string>={recent:'近期有心跳',stale:'心跳超时',unknown:'暂无记录'}
export function System(){
  const t=useT()
  const [rev,refresh]=useState(0),[page,setPage]=useState(0),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const state=useData<Status>('/system/status',rev)
  const backup=useData<BackupStatus>('/system/backup-status',rev)
  const events=useData<EventRow[]>('/system/security-events'+query({limit:30,offset:page*30}),rev)
  async function revoke(){
    if(!window.confirm(t('撤销全部登录会话？包括当前设备，需要重新登录。')))return
    setBusy(true);setError('')
    try{await api('/system/revoke-sessions','POST',{});window.dispatchEvent(new Event('session-expired'))}
    catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <Page title="系统安全中心" caption="运行心跳、安全配置和登录审计" action={<button onClick={()=>refresh(n=>n+1)}>{t("刷新")}</button>}>
    <State loading={state.loading} error={state.error}>{state.data&&<><div className="stats">
      <div className="stat"><span>{t("数据库")}</span><strong>{t(state.data.database==='connected'?'已连接':'异常')}</strong></div>
      <div className="stat"><span>{t("有效会话记录")}</span><strong>{state.data.active_sessions}</strong></div>
      {Object.entries(state.data.services).map(([name,s])=><div className="stat" key={name}><span>{name}</span><strong>{t(serviceLabels[s.status])}</strong><small>{s.last_seen?new Date(s.last_seen).toLocaleString():'—'}</small></div>)}
    </div><div className="panel"><h2>{t("安全配置")}</h2><dl><dt>Secure Cookie</dt><dd>{t(state.data.secure_cookie?'已启用':'本机 HTTP 模式')}</dd><dt>{t("私有域名")}</dt><dd>{t(state.data.private_hosts_configured?'已配置':'未配置')}</dd><dt>{t("插件边界")}</dt><dd>{t(state.data.plugin_boundary==='offline_container_and_trusted_online_process'?'离线独立容器 / 在线可信进程':'可信进程执行，非安全沙箱')}</dd></dl><button disabled={busy} onClick={()=>void revoke()}>{t("撤销全部会话")}</button>{error&&<p role="alert" className="error">{error}</p>}</div>
    <div className="panel"><h2>{t("任务状态统计")}</h2><div className="toolbar">{Object.entries(state.data.tasks).map(([k,v])=><span className="chip" key={k}>{k}: {v}</span>)}</div><small>{t("心跳为最近循环时间，不代表任务成功或完整服务健康。")}</small></div></>}</State>
    <div className="panel"><h2>{t("备份与恢复")}</h2>
      <State loading={backup.loading} error={backup.error}>{backup.data?.report?<><div className="stats"><div className="stat"><span>{t("备份数量")}</span><strong>{backup.data.report.count}</strong></div><div className="stat"><span>{t("校验通过")}</span><strong>{backup.data.report.verified_count}</strong></div><div className="stat"><span>{t("加密备份")}</span><strong>{backup.data.report.encrypted_count}</strong></div></div><p>最近报告：{new Date(backup.data.report.checked_at).toLocaleString()} · {backup.data.report.outcome} · {(backup.data.report.total_bytes/1048576).toFixed(1)} MiB</p><p>最新备份：{backup.data.report.latest?new Date(backup.data.report.latest).toLocaleString():'无'} · 报告中的间隔：{backup.data.report.schedule_hours??'未报告'} 小时</p><small>{t("宿主机最近报告，不代表调度仍运行或完成恢复验收。")}</small></>:<p>备份状态未提供或不可读取（{backup.data?.state??'未知'}），请按部署文档配置。</p>}</State>
      <p>{t("服务器端操作，不向网页暴露备份文件、密钥或恢复权限。")}</p><pre>python scripts/backup.py --key-file /private/backup.key create</pre><pre>python scripts/backup.py --key-file /private/backup.key loop --hours 24</pre><p>{t("恢复前校验并解密，只恢复到新数据库；详见部署文档。")}</p></div>
    <div className="panel"><h2>{t("登录安全审计")}</h2><p>{t("仅保存事件类别与时间，不记录密码、IP、令牌或笔记内容。")}</p><State loading={events.loading} error={events.error} empty={events.data?.length===0}>{events.data?.map(e=><div className="refrow" key={e.id}><strong>{t(labels[e.event]??e.event)}</strong><small>{new Date(e.created_at).toLocaleString()}</small></div>)}</State><Pager page={page} size={30} count={events.data?.length??0} setPage={setPage}/></div>
  </Page>
}
