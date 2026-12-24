import { useState } from 'react'
import { api, errorText, kinds, query } from '../api'
import type { History, Kind, Ref, Work, WorkInput } from '../api'
import { useData } from '../hooks'
import { Page, State } from '../components'
import { ProvenancePanel } from './Review'
import { PersonalPanel } from './PersonalPanel'
import { AliasPanel, CoverPanel } from './Enrichment'
import { useT } from '../i18n'
import { AdvancedSearch, initialFilters, useSearch } from './AdvancedSearch'

const emptyWork: WorkInput = {
  namespace: '', identifier: '', title: '', release_date: null, duration_minutes: null,
  description: null, studio_id: null, publisher_id: null, series_id: null, source_id: null,
  source_reference: null, people_ids: [], tag_ids: [],
}
type Filter = { kind: Kind; id: string; name: string }
type Props = { filter?: Filter; clearFilter: () => void }
export function Library({filter, clearFilter}: Props) {
  const t=useT()
  const [draft, setDraft] = useState(initialFilters)
  const [applied, setApplied] = useState(initialFilters)
  const [page, setPage] = useState(0)
  const [grid, setGrid] = useState(true)
  const [revision, refresh] = useState(0)
  const [detail, select] = useState<string | null>(null)
  const [creating, create] = useState(false)
  const size = 24
  const {data: result, error, loading} = useSearch(applied, filter ? {ref_kind:filter.kind,ref_id:filter.id} : {},page,size,revision)
  const data=result?.works
  const coverIds=useData<string[]>('/enrichment/cover-index?ids='+encodeURIComponent((data??[]).map(w=>w.id).join(',')),revision)
  const changed = () => { refresh(n => n+1); create(false); select(null) }
  if (creating) return <Page title="新增作品"><WorkEditor onClose={() => create(false)} onSaved={changed}/></Page>
  if (detail) return <WorkDetail id={detail} back={() => select(null)} changed={changed}/>
  return <Page title="作品资料库" caption="浏览、搜索和维护独立资料。" action={<button className="primary" onClick={() => create(true)}>{t('＋ 新增资料')}</button>}>
    {filter && <p>{t('关联筛选')}：{filter.name} <button onClick={() => {clearFilter(); setPage(0)}}>{t("清除")}</button></p>}
    <AdvancedSearch draft={draft} change={setDraft} apply={f=>{setApplied(f);setPage(0)}}/>
    <div className="toolbar"><span>{result?t('匹配 {n} 条',{n:result.total}):t('检索资料')}</span><button onClick={()=>setGrid(!grid)}>{t(grid?'列表视图':'网格视图')}</button></div>
    <State loading={loading} error={error} empty={data?.length === 0}>
      <div className={grid ? 'workgrid' : 'worklist'}>{data?.map(w => <button className="workcard" key={w.id} onClick={() => select(w.id)}>
        {coverIds.data?.includes(w.id)&&<img className="card-cover" loading="lazy" decoding="async" src={'/api/v1/enrichment/covers/'+w.id} alt=""/>}<span className="mono">{w.namespace} / {w.identifier}</span><strong>{w.title}</strong>
        <small>{w.release_date || t('日期未填写')}{w.archived ? ' · '+t('已归档') : ''}</small>
      </button>)}</div>
    </State>
    <div className="toolbar"><button disabled={!page||loading} onClick={()=>setPage(n=>n-1)}>{t('上一页')}</button><span>{t('第 {page} 页',{page:page+1})} / {Math.max(1,Math.ceil((result?.total??0)/size))}</span><button disabled={loading||!result||(page+1)*size>=result.total} onClick={()=>setPage(n=>n+1)}>{t('下一页')}</button></div>
  </Page>
}
function RefLabel({kind, id}: {kind: Kind; id: string}) {
  const r = useData<Ref>('/references/' + kind + '/' + id)
  return <span>{r.data?.name ?? (r.error ? id : '…')}</span>
}
export function WorkDetail({id, back, changed}: {id: string; back: () => void; changed: () => void}) {
  const t=useT()
  const {data: w, loading, error} = useData<Work>('/works/' + id)
  const history = useData<History[]>('/works/' + id + '/history')
  const [editing, edit] = useState(false)
  const [issue, setIssue] = useState('')
  const [busy, setBusy] = useState(false)
  async function archive() {
    if (!w || !window.confirm(w.archived ? '恢复此资料？' : '归档此资料？可稍后恢复。')) return
    setBusy(true); setIssue('')
    try { await api('/works/' + id + (w.archived ? '/restore' : ''), w.archived ? 'POST' : 'DELETE'); changed() }
    catch(e) { setIssue(errorText(e)) } finally {setBusy(false)}
  }
  return <Page title={w?.title ?? '作品详情'} rawTitle={Boolean(w)} action={<button onClick={back}>{t('返回资料库')}</button>}>
    <State loading={loading} error={error}>
      {w && (editing ? <WorkEditor initial={w} onClose={() => edit(false)} onSaved={changed}/> : <>
        <div className="panel"><div className="toolbar"><span className="mono">{w.namespace} / {w.identifier}</span>
          {!w.archived && <button onClick={() => edit(true)}>{t("编辑")}</button>}<button disabled={busy} onClick={archive}>{t(w.archived ? '恢复' : '归档')}</button></div>
          {issue && <p className="error">{issue}</p>}
          <dl><dt>{t("发行日期")}</dt><dd>{w.release_date || '—'}</dd><dt>{t("时长（分钟）")}</dt><dd>{w.duration_minutes ?? '—'}</dd>
          <dt>{t("说明")}</dt><dd className="preserve">{w.description || '—'}</dd>
          {([['studios',w.studio_id],['publishers',w.publisher_id],['series',w.series_id],['sources',w.source_id]] as [Kind,string|null][]).map(([kind,rid]) => <div className="dlrow" key={kind}><dt>{t(kinds[kind])}</dt><dd>{rid ? <RefLabel kind={kind} id={rid}/> : '—'}</dd></div>)}
          <dt>{t("人员")}</dt><dd>{w.people_ids.map(rid => <span className="chip" key={rid}><RefLabel kind="people" id={rid}/></span>)}</dd>
          <dt>{t("分类")}</dt><dd>{w.tag_ids.map(rid => <span className="chip" key={rid}><RefLabel kind="tags" id={rid}/></span>)}</dd>
          <dt>{t("来源记录")}</dt><dd>{w.namespace==='tvmaze'&&/^[1-9]\d{0,8}$/.test(w.identifier)
            ? <a href={'https://www.tvmaze.com/shows/'+w.identifier} target="_blank" rel="noreferrer">TVmaze · CC BY-SA</a>
            : w.source_reference || '—'}</dd></dl></div>
        <CoverPanel key={id} id={id}/>
        <AliasPanel key={id} kind="works" id={id}/>
        <PersonalPanel workId={id}/>
        <ProvenancePanel workId={id} archived={w.archived}/>
        <h2>{t('修改历史')}</h2><State loading={history.loading} error={history.error} empty={history.data?.length===0}>
          {history.data?.map(item => <details className="panel" key={item.id}><summary>{item.action} · {new Date(item.created_at).toLocaleString()}</summary>
            <pre>{JSON.stringify(item.snapshot,null,2)}</pre></details>)}</State>
      </>)}
    </State>
  </Page>
}
function ReferenceField({kind, value, onChange, multiple=false}: {
  kind: Kind; value: string[]; onChange: (v: string[]) => void; multiple?: boolean
}) {
  const t=useT()

  const [q,setQ] = useState('')
  const {data, error, loading} = useData<Ref[]>('/references/' + kind + query({q,limit:100}))
  const [selected,setSelected] = useState('')
  return <fieldset><legend>{t(kinds[kind])}</legend>
    <div className="toolbar"><input aria-label={t('搜索')+' '+t(kinds[kind])} placeholder={t("搜索字典")} value={q} maxLength={250} onChange={e=>{setQ(e.target.value);setSelected('')}}/>
      <select aria-label={'选择'+kinds[kind]} value={selected} onChange={e=>setSelected(e.target.value)}><option value="">{t("选择已有资料")}</option>
        {data?.map(r=><option key={r.id} value={r.id}>{r.name}</option>)}</select>
      <button type="button" disabled={!selected || loading} onClick={()=>{onChange(multiple ? [...new Set([...value,selected])] : [selected]);setSelected('')}}>{t("关联")}</button></div>
    {error && <small className="error">{error}</small>}
    {value.map(id=><span className="chip" key={id}><RefLabel kind={kind} id={id}/> <button type="button" onClick={()=>onChange(value.filter(v=>v!==id))} aria-label={t("移除关联")}>×</button></span>)}
    <small>{t("每次显示前 100 条，可搜索缩小范围。请先在字典页创建所需资料。")}</small>
  </fieldset>
}
function WorkEditor({initial,onClose,onSaved}: {initial?: Work; onClose: ()=>void; onSaved: ()=>void}) {
  const t=useT()
  const [v,setV] = useState<WorkInput>(() => initial ? Object.fromEntries(
    Object.keys(emptyWork).map(key => [key,initial[key as keyof WorkInput]])) as WorkInput : {...emptyWork})
  const [issue,setIssue] = useState(''); const [busy,setBusy] = useState(false)
  const field = <K extends keyof WorkInput,>(key: K,value: WorkInput[K]) => setV(old=>({...old,[key]:value}))
  return <form className="panel form" onSubmit={async e=>{e.preventDefault();setBusy(true);setIssue('')
    try {await api('/works'+(initial?'/'+initial.id:''),initial?'PUT':'POST',v);onSaved()}
    catch(e){setIssue(errorText(e))} finally{setBusy(false)}}}>
    <label>{t("命名空间")}<input required maxLength={80} value={v.namespace} onChange={e=>field('namespace',e.target.value)}/></label>
    <label>{t("编号")}<input required maxLength={160} value={v.identifier} onChange={e=>field('identifier',e.target.value)}/></label>
    <label>{t("作品名称")}<input required maxLength={500} value={v.title} onChange={e=>field('title',e.target.value)}/></label>
    <label>{t("发行日期")}<input type="date" value={v.release_date??''} onChange={e=>field('release_date',e.target.value||null)}/></label>
    <label>{t("时长（分钟）")}<input type="number" min={1} max={100000} value={v.duration_minutes??''} onChange={e=>field('duration_minutes',e.target.value?Number(e.target.value):null)}/></label>
    <label>{t("说明")}<textarea maxLength={20000} value={v.description??''} onChange={e=>field('description',e.target.value||null)}/></label>
    {([['studios','studio_id'],['publishers','publisher_id'],['series','series_id'],['sources','source_id']] as const).map(([kind,key])=>
      <ReferenceField key={kind} kind={kind} value={v[key]?[v[key]!]:[]} onChange={ids=>field(key,ids[0]??null)}/>)}
    <ReferenceField kind="people" multiple value={v.people_ids} onChange={ids=>field('people_ids',ids)}/>
    <ReferenceField kind="tags" multiple value={v.tag_ids} onChange={ids=>field('tag_ids',ids)}/>
    <label>{t("来源记录")}<input maxLength={500} value={v.source_reference??''} onChange={e=>field('source_reference',e.target.value||null)}/></label>
    {issue && <p role="alert" className="error">{issue}</p>}
    <div className="toolbar"><button className="primary" disabled={busy}>{t("保存")}</button><button type="button" onClick={onClose}>{t("取消")}</button></div>
  </form>
}
