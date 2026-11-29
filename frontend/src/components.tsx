import type { ReactNode } from 'react'
import { useT } from './i18n'
export function Page({ title, caption, action, children, rawTitle=false }: {
  title: string; rawTitle?: boolean; caption?: string; action?: ReactNode; children: ReactNode
}) {
  const t=useT()
  return <section className="page"><div className="pagehead"><div><h1>{rawTitle?title:t(title)}</h1>{caption&&<p>{t(caption)}</p>}</div>{action}</div>{children}</section>
}
export function State({ loading, error, empty, children }: {
  loading: boolean; error: string; empty?: boolean; children: ReactNode
}) {
  const t=useT()
  return loading ? <div className="loading-state" role="status" aria-busy="true"><span>{t('正在加载…')}</span><div className="skeleton" aria-hidden="true"/><div className="skeleton short" aria-hidden="true"/></div> : error ? <div className="error-state" role="alert">{error}</div>
    : empty ? <div className="empty">{t('没有符合条件的资料。')}</div> : <>{children}</>
}
export function Pager({ page, size, count, setPage }: {
  page: number; size: number; count: number; setPage: (n: number) => void
}) {
  const t=useT()
  return <div className="toolbar pagination"><button disabled={!page} onClick={() => setPage(page-1)}>{t('上一页')}</button>
    <span>{t('第 {page} 页',{page:page+1})}</span><button disabled={count < size} onClick={() => setPage(page+1)}>{t('下一页')}</button></div>
}
