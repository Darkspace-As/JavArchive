import { useT } from '../i18n'
import { useState } from 'react'
import { api, errorText, query } from '../api'
import { useData } from '../hooks'
import { Page, Pager, State } from '../components'

type Plugin = {
  manifest: {id: string; name: string; version: string; sdk_version: number;
    kind: string; description: string; permissions: string[]};
  permission:{builtin:boolean;approved:boolean;compatible:boolean;fingerprint:string;distribution:string;distribution_version:string};
  source_only?: boolean; enabled: boolean; config: Record<string,unknown>;
  config_schema: Record<string,unknown>; input_schema: Record<string,unknown>
}
type Run = {id:string; plugin_version:string; mode:string; status:string; produced:number;
  created:number; skipped:number; error:string|null; started_at:string; finished_at:string|null}
type Result = {run_id:string; produced:number; created:number; skipped:number; works:unknown[]}

function jsonObject(text:string): Record<string,unknown> {
  const value: unknown = JSON.parse(text)
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('请输入 JSON 对象')
  return value as Record<string,unknown>
}

export function Plugins() {
  const t=useT()
  const [rev, refresh] = useState(0)
  const [selected,setSelected] = useState<string|null>(null)
  const state = useData<Plugin[]>('/plugins',rev)
  const plugin = state.data?.find(p=>p.manifest.id===selected)
  if (selected && plugin) return <PluginDetail key={selected} initial={plugin} back={()=>{setSelected(null);refresh(n=>n+1)}}/>
  return <Page title="插件中心" caption="扩展资料处理能力。仅加载服务器安装并审核过的插件。">
    <State loading={state.loading} error={state.error} empty={state.data?.length===0}>
      <div className="workgrid">{state.data?.map(p=><button className="workcard" key={p.manifest.id} onClick={()=>setSelected(p.manifest.id)}>
        <span className="mono">{p.manifest.id}</span><strong>{p.manifest.name}</strong>
        <small>{p.manifest.description}</small><span>{p.manifest.kind} · v{p.manifest.version} · {p.enabled?'已启用':'已停用'}</span>
      </button>)}</div>
    </State>
    <div className="panel"><h2>{t("安装与更新")}</h2><p>{t("本版支持独立 Python 包及 entry point 注册。安装可信插件需要服务器管理员审核、安装并重建或重启容器，不允许网页上传并执行任意代码。")}</p>
      <p>{t("在线来源只允许在数据采集中心经授权配置、预览及提交任务。")}</p></div>
  </Page>
}

function PluginDetail({initial,back}:{initial:Plugin;back:()=>void}) {
  const t=useT()
  const [p,setP] = useState(initial)
  const [enabled,setEnabled] = useState(p.enabled)
  const [config,setConfig] = useState(JSON.stringify(p.config,null,2))
  const [payload,setPayload] = useState(p.manifest.kind==='provider'?'{}':'{\n  "works": []\n}')
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const [notice,setNotice] = useState('')
  const [result,setResult] = useState<Result|null>(null)
  const [revision,refresh] = useState(0)
  const [page,setPage] = useState(0)
  const size=20
  const root='/plugins/'+encodeURIComponent(p.manifest.id)
  const logs=useData<Run[]>(root+'/runs'+query({limit:size,offset:page*size}),revision)
  const dirty=enabled!==p.enabled||config!==JSON.stringify(p.config,null,2)
  async function approval(approved:boolean){
    if(!window.confirm(approved?'确认此服务器已安装的可信插件版本？':'撤销此插件审批并停用？'))return
    setBusy(true);setError('');setNotice('')
    try{const saved=await api<Plugin>(root+'/approval','PUT',{approved,fingerprint:p.permission.fingerprint});setP(saved);setEnabled(saved.enabled);setConfig(JSON.stringify(saved.config,null,2));setResult(null)}
    catch(e){setError(errorText(e))}finally{setBusy(false)}
  }
  async function save() {
    setBusy(true);setError('');setNotice('')
    try {
      const saved=await api<Plugin>(root+'/config','PUT',{enabled,config:jsonObject(config)})
      setP(saved);setEnabled(saved.enabled);setConfig(JSON.stringify(saved.config,null,2))
      setResult(null);setNotice('配置已保存')
    } catch(e){setError(errorText(e))} finally{setBusy(false)}
  }
  async function exportBatch(){
    setBusy(true);setError('');setResult(null)
    try{setResult(await api<Result>(root+'/export','POST',{limit:100,offset:0}));setNotice('已读取前100条未归档资料，可下载 JSON 输出')}
    catch(e){setError(errorText(e))}finally{setBusy(false);refresh(n=>n+1)}
  }
  async function run(mode:'preview'|'import') {
    if(p.source_only||!p.permission.approved)return
    if(mode==='import'&&!window.confirm('将插件本次输出导入资料库？重复编号将跳过。'))return
    setBusy(true);setError('');setNotice('');setResult(null)
    try{setResult(await api<Result>(root+'/run','POST',{mode,payload:jsonObject(payload)}));setNotice(mode==='preview'?'预览完成，未写入资料库':'导入完成')}
    catch(e){setError(errorText(e))}
    finally{setBusy(false);setPage(0);refresh(n=>n+1)}
  }
  return <Page title={p.manifest.name} caption={p.manifest.id+' · SDK '+p.manifest.sdk_version+' · '+p.manifest.version} action={<button onClick={back}>{t("返回插件中心")}</button>}>
    <div className="panel form"><h2>{t("配置与状态")}</h2><p>{p.manifest.description}</p>
      <p>发行包：{p.permission.distribution} · {p.permission.distribution_version} · {p.permission.compatible?'兼容':'不兼容'}</p><p>权限：{p.manifest.permissions.join('、')} · {p.permission.approved?'已审批':'未审批'}</p>
      {!p.permission.builtin&&<button disabled={busy||(!p.permission.approved&&!p.permission.compatible)} onClick={()=>void approval(!p.permission.approved)}>{p.permission.approved?'撤销审批':'批准当前版本'}</button>}
      <small>{t("离线执行使用独立无网络容器；安装包仍须由服务器管理员审核，审批不等于恶意代码沙箱。")}</small>
      <label className="inline"><span>{t("启用插件")}</span><input type="checkbox" checked={enabled} disabled={busy||!p.permission.approved||!p.permission.compatible} onChange={e=>setEnabled(e.target.checked)}/></label>
      <label>{t("配置 JSON（不要填入密码或令牌）")}<textarea value={config} onChange={e=>setConfig(e.target.value)} disabled={busy}/></label>
      <details><summary>{t("配置规范")}</summary><pre>{JSON.stringify(p.config_schema,null,2)}</pre></details>
      <button className="primary" disabled={busy} onClick={save}>{t("保存配置")}</button>
    </div>
    <div className="panel form"><h2>{t("执行插件")}</h2>
      {p.source_only&&<p>{t("此插件仅能通过已授权来源配置运行，请前往数据采集中心。")}</p>}
      {p.manifest.kind==='exporter'&&<button disabled={busy||!p.enabled||dirty} onClick={()=>void exportBatch()}>{t("读取资料库前100条并导出")}</button>}
      <label>{t("输入 JSON")}<textarea value={payload} onChange={e=>{setPayload(e.target.value);setResult(null)}} disabled={busy}/></label>
      <details><summary>{t("输入规范")}</summary><pre>{JSON.stringify(p.input_schema,null,2)}</pre></details>
      <p>{t("预览不写入资料库；导入会重新运行插件。当前仅适用可信插件与小批量资料。")}</p>
      <div className="toolbar"><button disabled={busy||!p.enabled||dirty||p.source_only===true} onClick={()=>run('preview')}>{t("预览")}</button>
      <button className="primary" disabled={busy||!p.enabled||dirty||p.source_only===true||p.manifest.kind==='exporter'} onClick={()=>run('import')}>{t("执行并导入")}</button></div>
      {dirty&&<small>{t("运行前请保存配置。")}</small>}
      {notice&&<p role="status">{notice}</p>}{error&&<p role="alert" className="error">{error}</p>}
      {result&&<><p>输出 {result.produced} 条 · 新增 {result.created} 条 · 跳过 {result.skipped} 条</p>
      {p.manifest.kind==='exporter'&&<button onClick={()=>{const url=URL.createObjectURL(new Blob([JSON.stringify({works:result.works},null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='plugin-export.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}}>{t("下载 JSON 输出")}</button>}
      {result.works.length>0&&<details open><summary>{t("预览结果")}</summary><pre>{JSON.stringify(result.works,null,2)}</pre></details>}</>}
    </div>
    <h2>{t("运行日志")}</h2><State loading={logs.loading} error={logs.error} empty={logs.data?.length===0}>
      {logs.data?.map(r=><div className="panel" key={r.id}><strong>{r.mode} · {r.status}</strong><p>{new Date(r.started_at).toLocaleString()} · v{r.plugin_version} · 输出 {r.produced} / 新增 {r.created} / 跳过 {r.skipped}</p>{r.error&&<p className="error">{r.error}</p>}</div>)}
    </State><Pager page={page} size={size} count={logs.data?.length??0} setPage={setPage}/>
  </Page>
}
