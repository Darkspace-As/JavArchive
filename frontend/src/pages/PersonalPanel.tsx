import { useT } from '../i18n'
import { useState } from 'react'
import { api, errorText, query } from '../api'
import { useData } from '../hooks'
import { Pager, State } from '../components'
import { ViewingDiary } from './ViewingDiary'

export type WatchStatus='untracked'|'planned'|'watching'|'watched'|'dropped'
export const watchLabels:Record<WatchStatus,string>={untracked:'未记录',planned:'计划观看',watching:'观看中',watched:'已观看',dropped:'已放弃'}
type PersonalRecord={work_id:string;favorite:boolean;rating:number|null;watch_status:WatchStatus;note:string|null;personal_tags:string[];revision:string|null;updated_at:string|null}
type Membership={id:string;name:string;count:number;enabled:boolean}
export type FollowKind='people'|'studios'|'series'

export function PersonalPanel({workId}:{workId:string}){
  const t=useT()
  const [rev,refresh]=useState(0)
  const record=useData<PersonalRecord>('/personal/works/'+workId,rev)
  return <div className="panel"><h2>{t("个人记录")}</h2><p>{t("独立保存，不会被资料同步或合并覆盖。")}</p>
    <State loading={record.loading} error={record.error}>
      {record.data&&<RecordEditor key={record.data.revision??'empty'} initial={record.data} reload={()=>refresh(n=>n+1)}/>}
    </State><ViewingDiary key={workId} workId={workId}/><Memberships workId={workId}/></div>
}
function RecordEditor({initial,reload}:{initial:PersonalRecord;reload:()=>void}){
  const t=useT()
  const [v,setV]=useState(initial)
  const [tag,setTag]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState(''),[notice,setNotice]=useState('')
  function patch<K extends keyof PersonalRecord>(key:K,value:PersonalRecord[K]){setV(old=>({...old,[key]:value}));setNotice('')}
  async function save(){
    setBusy(true);setError('');setNotice('')
    try{
      const body={favorite:v.favorite,rating:v.rating,watch_status:v.watch_status,note:v.note,personal_tags:v.personal_tags,revision:v.revision}
      setV(await api<PersonalRecord>('/personal/works/'+v.work_id,'PUT',body));setNotice(t('个人记录已保存'))
    }catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  function addTag(){
    const value=tag.trim()
    if(value&&v.personal_tags.length<30&&!v.personal_tags.includes(value)){patch('personal_tags',[...v.personal_tags,value]);setTag('')}
  }
  return <form className="form" onSubmit={e=>{e.preventDefault();void save()}}>
    <fieldset disabled={busy}><legend>{t("编辑个人记录")}</legend><label className="inline"><input type="checkbox" checked={v.favorite} onChange={e=>patch('favorite',e.target.checked)}/>{t("收藏作品")}</label>
    <label>{t("个人评分")}<select value={v.rating??''} onChange={e=>patch('rating',e.target.value?Number(e.target.value):null)}><option value="">{t("未评分")}</option>{Array.from({length:10},(_,i)=>i+1).map(n=><option key={n} value={n}>{n} / 10</option>)}</select></label>
    <label>{t("观看状态")}<select value={v.watch_status} onChange={e=>patch('watch_status',e.target.value as WatchStatus)}>{Object.entries(watchLabels).map(([k,label])=><option key={k} value={k}>{t(label)}</option>)}</select></label>
    <label>{t("私人笔记")}<textarea maxLength={10000} value={v.note??''} onChange={e=>patch('note',e.target.value||null)}/></label>
    <fieldset><legend>{t("个人标签（与公共分类分开）")}</legend><div className="toolbar"><input aria-label={t("新增个人标签")} maxLength={60} value={tag} onChange={e=>setTag(e.target.value)}/><button type="button" disabled={!tag.trim()||v.personal_tags.length>=30} onClick={addTag}>{t("添加")}</button></div>
      {v.personal_tags.map(t=><span className="chip" key={t}>{t}<button type="button" aria-label={'移除 '+t} onClick={()=>patch('personal_tags',v.personal_tags.filter(x=>x!==t))}>×</button></span>)}</fieldset></fieldset>
    <div className="toolbar"><button className="primary" disabled={busy}>{t("保存个人记录")}</button><button type="button" disabled={busy} onClick={()=>{if(window.confirm('重新读取服务器记录？未保存的修改将丢失。'))reload()}}>{t("重新读取")}</button></div>
    {notice&&<p role="status">{notice}</p>}{error&&<p role="alert" className="error">{error}</p>}
  </form>
}
function Memberships({workId}:{workId:string}){
  const t=useT()
  const [page,setPage]=useState(0),[rev,refresh]=useState(0),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const size=20
  const data=useData<Membership[]>('/personal/works/'+workId+'/collections'+query({limit:size,offset:page*size}),rev)
  async function toggle(c:Membership){
    setBusy(true);setError('')
    try{await api('/personal/collections/'+c.id+'/items/'+workId,'PUT',{enabled:!c.enabled});refresh(n=>n+1)}catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <div><h3>{t("加入收藏夹")}</h3><p>{t("可在个人空间创建收藏夹。")}</p>
    <State loading={data.loading} error={data.error} empty={data.data?.length===0}>{data.data?.map(c=><label className="inline" key={c.id}><input type="checkbox" checked={c.enabled} disabled={busy} onChange={()=>toggle(c)}/>{c.name} · {c.count} 条</label>)}</State>
    <Pager page={page} size={size} count={data.data?.length??0} setPage={setPage}/>{error&&<p className="error" role="alert">{error}</p>}</div>
}
export function FollowButton({kind,id,onChanged}:{kind:FollowKind;id:string;onChanged?:()=>void}){
  const [rev,refresh]=useState(0),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const path='/personal/following/'+kind+'/'+id
  const data=useData<{enabled:boolean}>(path,rev)
  return <><button disabled={busy||!data.data} onClick={async()=>{if(!data.data)return;setBusy(true);setError('');try{await api(path,'PUT',{enabled:!data.data.enabled});refresh(n=>n+1);onChanged?.()}catch(e){setError(errorText(e))}finally{setBusy(false)}}}>{data.data?.enabled?'取消关注':'关注'}</button>
    {(error||data.error)&&<small className="error">{error||data.error}</small>}</>
}
