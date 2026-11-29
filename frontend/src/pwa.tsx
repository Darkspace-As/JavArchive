import { useEffect, useState } from 'react'
import { useT } from './i18n'
interface InstallEvent extends Event {prompt():Promise<void>;userChoice:Promise<{outcome:string}>}
let pending:InstallEvent|null=null
export function initPwa(){
  window.addEventListener('beforeinstallprompt',event=>{
    event.preventDefault();pending=event as InstallEvent;window.dispatchEvent(new Event('install-ready'))
  })
  window.addEventListener('appinstalled',()=>{pending=null;window.dispatchEvent(new Event('install-ready'))})
  if(import.meta.env.PROD&&window.isSecureContext&&'serviceWorker' in navigator){
    navigator.serviceWorker.register('/sw.js',{scope:'/',updateViaCache:'none'}).catch(()=>{/* installation remains optional */})
  }
}
export function InstallPanel(){
  const t=useT()
  const [available,setAvailable]=useState(Boolean(pending))
  const [standalone,setStandalone]=useState(()=>window.matchMedia('(display-mode: standalone)').matches||Boolean((navigator as Navigator&{standalone?:boolean}).standalone))
  useEffect(()=>{const change=()=>setAvailable(Boolean(pending));const media=window.matchMedia('(display-mode: standalone)');const installed=()=>setStandalone(media.matches||Boolean((navigator as Navigator&{standalone?:boolean}).standalone))
    window.addEventListener('install-ready',change);window.addEventListener('appinstalled',installed);media.addEventListener('change',installed)
    return()=>{window.removeEventListener('install-ready',change);window.removeEventListener('appinstalled',installed);media.removeEventListener('change',installed)}
  },[])
  async function install(){const event=pending;if(!event)return;pending=null;setAvailable(false);try{await event.prompt();await event.userChoice}catch{/* manual browser install remains available */}}
  return <div className="panel"><h2>{t('安装到主屏幕')}</h2>
    {standalone?<p>{t('已在独立窗口运行')}</p>:<p>{t('在 iPhone/iPad 的 Safari 分享菜单选择“添加到主屏幕”。其他浏览器可使用安装菜单（若支持）。')}</p>}
    {!standalone&&available&&<button className="primary" onClick={()=>void install()}>{t('安装应用')}</button>}
    {!window.isSecureContext&&<p>{t('安装需要 HTTPS 或 localhost 安全上下文；当前不开放公网。')}</p>}
    <p>{t('离线时仅显示连接提示，不缓存私人资料。')}</p></div>
}
export function ConnectionNotice(){
  const t=useT(),[online,setOnline]=useState(navigator.onLine)
  useEffect(()=>{const update=()=>setOnline(navigator.onLine);window.addEventListener('online',update);window.addEventListener('offline',update);return()=>{window.removeEventListener('online',update);window.removeEventListener('offline',update)}},[])
  return online?null:<div className="notice" role="status">{t('网络已断开，重新连接后刷新页面。')}</div>
}
