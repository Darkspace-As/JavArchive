import { useT } from '../i18n'
import { useState } from 'react'
import { api, download, errorText, kinds, query } from '../api'
import type { Kind, Ref } from '../api'
import { useData } from '../hooks'
import { Page, Pager, State } from '../components'
import { WorkDetail } from './Library'
import { watchLabels, FollowButton } from './PersonalPanel'
import type { WatchStatus, FollowKind } from './PersonalPanel'

type Summary={viewings:number;records:number;favorites:number;rated:number;average_rating:number|null;notes:number;collections:number;following:Record<string,number>;watch_status:Record<WatchStatus,number>}
type Item={work_id:string;title:string;namespace:string;identifier:string;archived:boolean}
type RecordItem=Item&{favorite:boolean;rating:number|null;watch_status:WatchStatus;note:string|null;personal_tags:string[]}
type Collection={id:string;name:string;description:string|null;count:number}
type Follow={entity_id:string;name:string;created_at:string}
type EventRow={id:string;action:string;target_type:string;target_id:string;created_at:string}
const actions:Record<string,string>={record_updated:'更新个人记录',collection_created:'创建收藏夹',collection_updated:'修改收藏夹',collection_deleted:'删除收藏夹',collection_add:'加入收藏夹',collection_remove:'移出收藏夹',follow:'关注',unfollow:'取消关注'}
type Tab='records'|'favorites'|'collections'|'following'|'events'
export function Personal({related}:{related:(kind:Kind,ref:Ref)=>void}){
  const t=useT()
  const [tab,setTab]=useState<Tab>('favorites'),[detail,setDetail]=useState<string|null>(null),[rev,refresh]=useState(0),[error,setError]=useState(''),[busy,setBusy]=useState(false)
  const summary=useData<Summary>('/personal/summary',rev)
  const changed=()=>{setDetail(null);refresh(n=>n+1)}
  if(detail)return <WorkDetail id={detail} back={changed} changed={changed}/>
  return <Page title="个人空间" caption="收藏、私人笔记、评分、观看状态及关注均与来源资料独立。" action={<button disabled={busy} onClick={async()=>{if(!window.confirm('导出包含私人笔记与观看日记的 JSON？请妥善保管文件。'))return;setBusy(true);setError('');try{await download('/personal/export','javarchive-personal.json')}catch(e){setError(errorText(e))}finally{setBusy(false)}}}>{t("导出个人资料")}</button>}>
    {error&&<p role="alert" className="error">{error}</p>}
    <State loading={summary.loading} error={summary.error}>{summary.data&&<><div className="stats">
      {([['favorites','收藏作品'],['collections','收藏夹'],['rated','已评分'],['notes','私人笔记'],['records','已保存记录']] as const).map(([k,label])=><div className="stat" key={k}><span>{label}</span><strong>{summary.data?.[k]}</strong></div>)}
      <div className="stat"><span>{t("观看次数")}</span><strong>{summary.data.viewings}</strong></div>
      <div className="stat"><span>{t("平均评分")}</span><strong>{summary.data.average_rating===null?'—':Number(summary.data.average_rating).toFixed(1)}</strong></div>
    </div><div className="toolbar">{Object.entries(summary.data.watch_status).map(([k,v])=><span className="chip" key={k}>{watchLabels[k as WatchStatus]} {v}</span>)}<span className="chip">关注 {Object.values(summary.data.following).reduce((a,b)=>a+b,0)}</span></div></>}</State>
    <div className="toolbar" aria-label={t("个人空间导航")}>{([['favorites','我的收藏'],['records','个人记录'],['collections','收藏夹'],['following','关注'],['events','操作历史']] as [Tab,string][]).map(([k,label])=><button key={k} aria-pressed={tab===k} className={tab===k?'primary':''} onClick={()=>setTab(k)}>{label}</button>)}</div>
    {(tab==='favorites'||tab==='records')&&<Records key={tab} favorite={tab==='favorites'} open={setDetail} revision={rev}/>}
    {tab==='collections'&&<Collections open={setDetail} changed={()=>refresh(n=>n+1)} revision={rev}/>}
    {tab==='following'&&<Following related={related} changed={()=>refresh(n=>n+1)} revision={rev}/>}
    {tab==='events'&&<Events revision={rev}/>}
  </Page>
}
function WorkCard({w,open}:{w:Item;open:(id:string)=>void}){
  const t=useT()
  return <button className="workcard" onClick={()=>open(w.work_id)}><span className="mono">{w.namespace} / {w.identifier}</span><strong>{w.title}</strong>{w.archived&&<small>{t("已归档")}</small>}</button>
}
function Records({favorite,open,revision}:{favorite:boolean;open:(id:string)=>void;revision:number}){
  const t=useT()
  const [page,setPage]=useState(0),[status,setStatus]=useState('')
  const size=24
  const data=useData<RecordItem[]>('/personal/records'+query({favorite,...(status?{status}:{}),limit:size,offset:page*size}),revision)
  return <><div className="toolbar"><label>{t("观看状态")}<select value={status} onChange={e=>{setStatus(e.target.value);setPage(0)}}><option value="">{t("全部")}</option>{Object.entries(watchLabels).map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label></div>
    <State loading={data.loading} error={data.error} empty={data.data?.length===0}>{data.data?.map(w=><div className="panel" key={w.work_id}><WorkCard w={w} open={open}/><p>{watchLabels[w.watch_status]} · {w.rating===null?'未评分':w.rating+'/10'} {w.favorite?' · 已收藏':''}</p>
      {w.personal_tags.map(tag=><span className="chip" key={tag}>{tag}</span>)}{w.note&&<details><summary>{t("私人笔记")}</summary><p className="preserve">{w.note}</p></details>}</div>)}</State>
    <Pager page={page} size={size} count={data.data?.length??0} setPage={setPage}/></>
}
function Collections({open,changed,revision}:{open:(id:string)=>void;changed:()=>void;revision:number}){
  const t=useT()
  const [page,setPage]=useState(0),[selected,setSelected]=useState<Collection|null>(null),[edit,setEdit]=useState<string|null>(null),[name,setName]=useState(''),[description,setDescription]=useState(''),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const size=20
  const data=useData<Collection[]>('/personal/collections'+query({limit:size,offset:page*size}),revision)
  if(selected)return <CollectionItems collection={selected} open={open} back={()=>{setSelected(null);changed()}}/>
  async function save(){
    setBusy(true);setError('')
    try{await api('/personal/collections'+(edit?'/'+edit:''),edit?'PUT':'POST',{name,description:description||null});setEdit(null);setName('');setDescription('');setPage(0);changed()}catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  async function remove(c:Collection){
    if(!window.confirm('删除收藏夹 '+c.name+'？不会删除作品或个人记录。'))return
    setBusy(true);setError('')
    try{await api('/personal/collections/'+c.id,'DELETE');setPage(0);changed()}catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <><form className="panel form" onSubmit={e=>{e.preventDefault();void save()}}><h2>{edit?'编辑收藏夹':'新建收藏夹'}</h2>
    <label>{t("名称")}<input required maxLength={100} value={name} onChange={e=>setName(e.target.value)}/></label><label>{t("说明")}<textarea maxLength={1000} value={description} onChange={e=>setDescription(e.target.value)}/></label>
    <div className="toolbar"><button disabled={busy} className="primary">{t("保存")}</button>{edit&&<button type="button" onClick={()=>{setEdit(null);setName('');setDescription('')}}>{t("取消编辑")}</button>}</div></form>
    {error&&<p role="alert" className="error">{error}</p>}
    <State loading={data.loading} error={data.error} empty={data.data?.length===0}>{data.data?.map(c=><div className="panel" key={c.id}><strong>{c.name} · {c.count} 条</strong><p>{c.description}</p><div className="toolbar"><button onClick={()=>setSelected(c)}>{t("浏览")}</button><button onClick={()=>{setEdit(c.id);setName(c.name);setDescription(c.description??'')}}>{t("编辑")}</button><button disabled={busy} onClick={()=>remove(c)}>{t("删除")}</button></div></div>)}</State>
    <Pager page={page} size={size} count={data.data?.length??0} setPage={setPage}/></>
}
function CollectionItems({collection,open,back}:{collection:Collection;open:(id:string)=>void;back:()=>void}){
  const t=useT()
  const [page,setPage]=useState(0),[rev,refresh]=useState(0),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const size=24,path='/personal/collections/'+collection.id+'/items'
  const data=useData<Item[]>(path+query({limit:size,offset:page*size}),rev)
  return <><div className="toolbar"><h2>{collection.name}</h2><button onClick={back}>{t("返回收藏夹")}</button></div>{error&&<p role="alert" className="error">{error}</p>}
    <State loading={data.loading} error={data.error} empty={data.data?.length===0}>{data.data?.map(w=><div className="panel" key={w.work_id}><WorkCard w={w} open={open}/><button disabled={busy} onClick={async()=>{setBusy(true);setError('');try{await api(path+'/'+w.work_id,'PUT',{enabled:false});setPage(0);refresh(n=>n+1)}catch(e){setError(errorText(e))}finally{setBusy(false)}}}>{t("移出收藏夹")}</button></div>)}</State>
    <Pager page={page} size={size} count={data.data?.length??0} setPage={setPage}/></>
}
function Following({related,changed,revision}:{related:(kind:Kind,ref:Ref)=>void;changed:()=>void;revision:number}){
  const t=useT()
  const [kind,setKind]=useState<FollowKind>('people'),[page,setPage]=useState(0),[q,setQ]=useState('')
  const size=20
  const data=useData<Follow[]>('/personal/following/'+kind+query({limit:size,offset:page*size}),revision)
  const candidates=useData<Ref[]>('/references/'+kind+query({q,limit:20}),revision)
  return <><div className="toolbar"><label>{t("关注类型")}<select value={kind} onChange={e=>{setKind(e.target.value as FollowKind);setPage(0);setQ('')}}>{(['people','studios','series'] as const).map(k=><option key={k} value={k}>{kinds[k]}</option>)}</select></label><button onClick={changed}>{t("刷新关注与统计")}</button></div>
    <State loading={data.loading} error={data.error} empty={data.data?.length===0}>{data.data?.map(r=><div className="refrow" key={r.entity_id}><strong>{r.name}</strong><div className="toolbar"><button onClick={()=>related(kind,{id:r.entity_id,name:r.name,created_at:r.created_at})}>{t("关联作品")}</button><FollowButton kind={kind} id={r.entity_id} onChanged={changed}/></div></div>)}</State>
    <Pager page={page} size={size} count={data.data?.length??0} setPage={setPage}/>
    <div className="panel"><h2>{t("发现并关注已有字典")}</h2><input aria-label={t("搜索关注对象")} value={q} maxLength={250} onChange={e=>setQ(e.target.value)} placeholder={t("搜索名称")}/><State loading={candidates.loading} error={candidates.error} empty={candidates.data?.length===0}>{candidates.data?.map(r=><div className="refrow" key={r.id}><strong>{r.name}</strong><FollowButton key={kind+':'+r.id+':'+revision} kind={kind} id={r.id} onChanged={changed}/></div>)}</State></div></>
}
function Events({revision}:{revision:number}){
  const t=useT()
  const [page,setPage]=useState(0),size=30
  const state=useData<EventRow[]>('/personal/events'+query({limit:size,offset:page*size}),revision)
  return <><p>{t("仅记录主动保存、收藏夹、关注操作等变更，不记录浏览行为或笔记内容。")}</p><State loading={state.loading} error={state.error} empty={state.data?.length===0}>{state.data?.map(e=><div className="refrow" key={e.id}><div><strong>{actions[e.action]??e.action}</strong><p>{e.target_type} · {e.target_id}</p></div><small>{new Date(e.created_at).toLocaleString()}</small></div>)}</State><Pager page={page} size={size} count={state.data?.length??0} setPage={setPage}/></>
}
