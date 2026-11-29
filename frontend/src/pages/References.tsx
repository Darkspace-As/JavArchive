import { useT } from '../i18n'
import { useState } from 'react'
import { api, errorText, kinds, query } from '../api'
import type { Kind, Ref } from '../api'
import { useData } from '../hooks'
import { Page, Pager, State } from '../components'
import { FollowButton } from './PersonalPanel'
import { AliasPanel } from './Enrichment'
export function References({kind, related}: {kind: Kind; related: (kind: Kind, ref: Ref) => void}) {
  const t=useT()
  const [aliasId,setAliasId]=useState<string|null>(null)
  const [q,setQ] = useState(''); const [page,setPage] = useState(0); const [rev,refresh] = useState(0)
  const [name,setName] = useState(''); const [id,setId] = useState<string|null>(null)
  const [busy,setBusy] = useState(false); const [issue,setIssue] = useState('')
  const path = '/references/'+kind, size=30
  const {data,loading,error} = useData<Ref[]>(path+query({q,limit:size,offset:page*size}),rev)
  const clear=()=>{setName('');setId(null);refresh(n=>n+1)}
  async function remove(ref: Ref) {
    if (!window.confirm('删除字典项 '+ref.name+'？已关联的项不能删除。'))return
    setBusy(true);setIssue('')
    try{await api(path+'/'+ref.id,'DELETE');clear()}catch(e){setIssue(errorText(e))}finally{setBusy(false)}
  }
  return <Page title={t(kinds[kind])+' · '+t('资料库')} rawTitle caption="维护独立字典，并查看关联作品。">
    <form className="panel toolbar" onSubmit={async e=>{e.preventDefault();setBusy(true);setIssue('')
      try{await api(path+(id?'/'+id:''),id?'PUT':'POST',{name});clear()}catch(e){setIssue(errorText(e))}finally{setBusy(false)}}}>
      <input aria-label={t("资料名称")} required maxLength={250} placeholder={t(id?'编辑名称':'新增名称')} value={name} onChange={e=>setName(e.target.value)}/>
      <button className="primary" disabled={busy}>{id?'保存修改':'新增'}</button>{id&&<button type="button" onClick={()=>{setName('');setId(null)}}>{t("取消")}</button>}
    </form>{issue&&<p className="error" role="alert">{issue}</p>}
    <div className="toolbar"><input aria-label={t("搜索字典")} placeholder={t("搜索名称")} maxLength={250} value={q} onChange={e=>{setQ(e.target.value);setPage(0)}}/></div>
    {aliasId&&(kind==='people'||kind==='studios')&&<><button onClick={()=>{setAliasId(null);refresh(n=>n+1)}}>{t("关闭别名编辑")}</button><AliasPanel key={aliasId} kind={kind} id={aliasId}/></>}
    <State loading={loading} error={error} empty={data?.length===0}>
      {data?.map(ref=><div className="refrow" key={ref.id}><strong>{ref.name}</strong><div className="toolbar">
        {(kind==='people'||kind==='studios'||kind==='series')&&<FollowButton kind={kind} id={ref.id}/>}
        {(kind==='people'||kind==='studios')&&<button onClick={()=>setAliasId(ref.id)}>{t("别名")}</button>}<button onClick={()=>related(kind,ref)}>{t("关联作品")}</button><button onClick={()=>{setName(ref.name);setId(ref.id)}}>{t("编辑")}</button>
        <button disabled={busy} onClick={()=>remove(ref)}>{t("删除")}</button></div></div>)}
    </State><Pager page={page} size={size} count={data?.length??0} setPage={setPage}/>
  </Page>
}
