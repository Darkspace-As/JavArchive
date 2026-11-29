import { useT } from '../i18n'
import { useState } from 'react'
import { api, download, errorText, query } from '../api'
import { Page } from '../components'
export function DataCenter() {
  const t=useT()
  const [format,setFormat]=useState<'json'|'csv'>('json');const [file,setFile]=useState<File|null>(null)
  const [busy,setBusy]=useState(false);const [result,setResult]=useState('');const [error,setError]=useState('')
  const [offset,setOffset]=useState(0)
  return <Page title="数据中心" caption="仅导入有权使用的资料；重复编号跳过，不覆盖已有数据。">
    <form className="panel form" onSubmit={async e=>{e.preventDefault();if(!file)return;setBusy(true);setError('');setResult('')
      try{if(file.size>2_000_000)throw new Error('文件不得超过 2 MB')
        const text=await file.text(); const body=format==='json'?JSON.parse(text.replace(/^\uFEFF/,'')):text
        const r=await api<{created:number;skipped:number}>('/import/'+format,'POST',body,format==='csv')
        setResult('新增 '+r.created+' 条，跳过 '+r.skipped+' 条')
      }catch(e){setError(errorText(e))}finally{setBusy(false)}}}>
      <h2>{t("导入")}</h2><label>{t("格式")}<select value={format} onChange={e=>{setFormat(e.target.value as 'json'|'csv');setFile(null)}}>
        <option value="json">JSON</option><option value="csv">CSV</option></select></label>
      <input key={format} type="file" accept={format==='json'?'.json':'.csv'} required onChange={e=>setFile(e.target.files?.[0]??null)}/>
      <small>{t("最多 500 条；JSON 使用 works 数组；CSV 至少包含 namespace、identifier、title。")}</small>
      <button className="primary" disabled={busy||!file}>{t("导入资料")}</button>
    </form>
    <div className="panel form"><h2>{t("导出")}</h2><p>{t("每次最多 500 条未归档作品，关联 UUID 仅适用于同一数据库，不是完整备份。")}</p>
      <label>{t("起始偏移量")}<input type="number" min={0} step={500} value={offset} onChange={e=>setOffset(Math.max(0,Math.floor(Number(e.target.value)||0)))}/></label>
      <div className="toolbar">{(['json','csv'] as const).map(ext=><button key={ext} disabled={busy} onClick={async()=>{setBusy(true);setError('')
        try{await download('/export/'+ext+query({limit:500,offset}),'works-'+offset+'.'+ext)}catch(e){setError(errorText(e))}finally{setBusy(false)}}}>导出 {ext.toUpperCase()}</button>)}</div>
    </div>{result&&<p role="status">{result}</p>}{error&&<p role="alert" className="error">{error}</p>}
  </Page>
}
