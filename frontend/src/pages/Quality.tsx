import { useT } from '../i18n'
import { useState } from 'react'
import { query } from '../api'
import { useData } from '../hooks'
import { Page, Pager, State } from '../components'

const fields:Record<string,string>={release_date:'发行日期',duration_minutes:'时长',description:'说明',source_reference:'来源记录'}
type Summary={works:number;missing:Record<string,number>;duplicate_candidate_groups:number;pending_conflicts:number}
type Missing={id:string;namespace:string;identifier:string;title:string}
type Duplicate={identifier:string;count:number}
type SourceStats={source_id:string;name:string;pending:number;running:number;succeeded:number;failed:number;cancelled:number;success_rate:number|null}
export function Quality(){
  const t=useT()
  const [rev,refresh]=useState(0),[field,setField]=useState('release_date'),[page,setPage]=useState(0),[dupPage,setDupPage]=useState(0),[days,setDays]=useState(30),[statsPage,setStatsPage]=useState(0)
  const size=20
  const summary=useData<Summary>('/quality/summary',rev)
  const missing=useData<Missing[]>('/quality/missing'+query({field,limit:size,offset:page*size}),rev)
  const duplicates=useData<Duplicate[]>('/quality/duplicates'+query({limit:size,offset:dupPage*size}),rev)
  const stats=useData<SourceStats[]>('/quality/collection'+query({days,limit:size,offset:statsPage*size}),rev)
  return <Page title="数据质量中心" caption="只读检查：缺失字段、重复候选、待审核冲突与来源运行统计。" action={<button onClick={()=>refresh(n=>n+1)}>{t("刷新")}</button>}>
    <State loading={summary.loading} error={summary.error}>{summary.data&&<div className="stats">
      <div className="stat"><span>{t("有效作品")}</span><strong>{summary.data.works}</strong></div>
      <div className="stat"><span>{t("重复编号候选组")}</span><strong>{summary.data.duplicate_candidate_groups}</strong></div>
      <div className="stat"><span>{t("待审核冲突")}</span><strong>{summary.data.pending_conflicts}</strong></div>
      {Object.entries(summary.data.missing).map(([k,v])=><button className="stat" key={k} onClick={()=>{setField(k);setPage(0)}}><span>{t('缺失')} · {t(fields[k])}</span><strong>{v}</strong></button>)}
    </div>}</State>
    <div className="panel"><h2>{t("缺失字段")}</h2><label>{t("字段")} <select value={field} onChange={e=>{setField(e.target.value);setPage(0)}}>{Object.entries(fields).map(([k,v])=><option key={k} value={k}>{t(v)}</option>)}</select></label>
      <State loading={missing.loading} error={missing.error} empty={missing.data?.length===0}>{missing.data?.map(w=><div className="refrow" key={w.id}><strong>{w.title}</strong><small>{w.namespace} / {w.identifier}</small></div>)}</State><Pager page={page} size={size} count={missing.data?.length??0} setPage={setPage}/></div>
    <div className="panel"><h2>{t("重复编号候选")}</h2><p>{t("跨命名空间的相同规范编号仅是候选，不代表同一作品，不自动删除或合并。")}</p>
      <State loading={duplicates.loading} error={duplicates.error} empty={duplicates.data?.length===0}>{duplicates.data?.map(d=><div className="refrow" key={d.identifier}><strong>{d.identifier}</strong><span>{d.count} 条记录</span></div>)}</State><Pager page={dupPage} size={size} count={duplicates.data?.length??0} setPage={setDupPage}/></div>
    <div className="panel"><h2>{t("来源任务统计")}</h2><label>{t("任务提交时间范围")} <select value={days} onChange={e=>{setDays(Number(e.target.value));setStatsPage(0)}}><option value={7}>{t("7 天")}</option><option value={30}>{t("30 天")}</option><option value={90}>{t("90 天")}</option><option value={365}>{t("365 天")}</option></select></label>
      <p>{t("成功率 = 成功任务 /（成功 + 失败）；排队、运行、取消不计入分母，自动重试仍视为同一任务。")}</p>
      <State loading={stats.loading} error={stats.error} empty={stats.data?.length===0}>{stats.data?.map(s=><div className="refrow" key={s.source_id}><div><strong>{s.name}</strong><p>成功 {s.succeeded} · 失败 {s.failed} · 排队 {s.pending} · 运行 {s.running} · 取消 {s.cancelled}</p></div><strong>{s.success_rate===null?'—':(s.success_rate*100).toFixed(1)+'%'}</strong></div>)}</State><Pager page={statsPage} size={size} count={stats.data?.length??0} setPage={setStatsPage}/></div>
  </Page>
}
