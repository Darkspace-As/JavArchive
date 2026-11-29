import { useT } from '../i18n'
import { useState } from 'react'
import { api, errorText } from '../api'
import { useData } from '../hooks'
import { State } from '../components'

type Alias={language:'und'|'zh-CN'|'en'|'ja';name:string}
type AliasKind='works'|'people'|'studios'
type CoverInfo={sha256:string;width:number;height:number;authorization_note:string;updated_at:string}
export function AliasPanel({kind,id}:{kind:AliasKind;id:string}){
  const t=useT()
  const [revision,refresh]=useState(0)
  const [draft,setDraft]=useState<Alias[]|null>(null)
  const [name,setName]=useState(''),[language,setLanguage]=useState<Alias['language']>('und')
  const [busy,setBusy]=useState(false),[error,setError]=useState('')
  const path='/enrichment/aliases/'+kind+'/'+id
  const state=useData<{aliases:Alias[]}>(path,revision)
  const rows=draft??state.data?.aliases??[]
  async function save(){
    setBusy(true);setError('')
    try{await api(path,'PUT',{aliases:rows});setDraft(null);refresh(n=>n+1)}
    catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <div className="panel form"><h2>{t("别名与多语言名称")}</h2>
    <p>{t("保留原始名称；独立管理搜索别名，不随采集覆盖。")}</p>
    <State loading={state.loading} error={state.error}>
      {rows.map((a,i)=><div className="toolbar" key={i}><span>{a.language} · {a.name}</span><button disabled={busy} onClick={()=>setDraft(rows.filter((_,j)=>i!==j))}>{t("移除")}</button></div>)}
      <div className="toolbar"><select aria-label={t("别名语言")} value={language} onChange={e=>setLanguage(e.target.value as Alias['language'])}>
        <option value="und">{t("未指定")}</option><option value="zh-CN">简体中文</option><option value="en">English</option><option value="ja">日本語</option></select>
        <input aria-label={t("别名")} value={name} maxLength={500} onChange={e=>setName(e.target.value)}/>
        <button disabled={busy||!name.trim()||rows.length>=30} onClick={()=>{setDraft([...rows,{language,name:name.trim()}]);setName('')}}>{t("添加")}</button></div>
      <div className="toolbar"><button className="primary" disabled={busy||draft===null} onClick={()=>void save()}>{t("保存别名")}</button><button disabled={busy||draft===null} onClick={()=>setDraft(null)}>{t("取消修改")}</button></div>
    </State>{error&&<p role="alert" className="error">{error}</p>}</div>
}
export function CoverPanel({id}:{id:string}){
  const t=useT()
  const [revision,refresh]=useState(0),[file,setFile]=useState<File|null>(null),[note,setNote]=useState('')
  const [busy,setBusy]=useState(false),[error,setError]=useState('')
  const state=useData<CoverInfo|null>('/enrichment/cover-info/'+id,revision)
  const path='/enrichment/covers/'+id
  async function save(){
    if(!file)return
    setBusy(true);setError('')
    try{
      if(file.size>1000000)throw new Error('图片不得超过 1 MB')
      const bytes=new Uint8Array(await file.arrayBuffer())
      let binary='';for(const b of bytes)binary+=String.fromCharCode(b)
      await api(path,'PUT',{data:btoa(binary),authorization_note:note})
      setFile(null);setNote('');refresh(n=>n+1)
    }catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  async function remove(){
    if(!window.confirm('移除此作品的封面？'))return
    setBusy(true);setError('')
    try{await api(path,'DELETE');refresh(n=>n+1)}catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  return <div className="panel form"><h2>{t("私人封面")}</h2><p>{t("仅导入有权使用的非露骨 JPEG/PNG 图片。服务器会缩小并重新编码，移除原始文件元数据。")}</p>
    <State loading={state.loading} error={state.error}>
      {state.data&&<><img className="detail-cover" src={'/api/v1'+path+'?v='+state.data.sha256} alt="资料封面"/><small>{state.data.width} × {state.data.height} · {state.data.authorization_note}</small><button disabled={busy} onClick={()=>void remove()}>{t("移除封面")}</button></>}
      <label>{t("选择文件")}<input key={revision} type="file" accept="image/jpeg,image/png" disabled={busy} onChange={e=>setFile(e.target.files?.[0]??null)}/></label>
      <label>{t("授权说明")}<input value={note} maxLength={500} onChange={e=>setNote(e.target.value)}/></label>
      <button className="primary" disabled={busy||!file||!note.trim()} onClick={()=>void save()}>{t("保存封面")}</button>
    </State>{error&&<p role="alert" className="error">{error}</p>}</div>
}
