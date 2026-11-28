import type { ReactNode } from 'react'
export function Page({ title, caption, action, children }: {
  title: string; caption?: string; action?: ReactNode; children: ReactNode
}) {
  return <section><div className="pagehead"><div><h1>{title}</h1><p>{caption}</p></div>{action}</div>{children}</section>
}
export function State({ loading, error, empty, children }: {
  loading: boolean; error: string; empty?: boolean; children: ReactNode
}) {
  return loading ? <p role="status">正在加载…</p> : error ? <p className="error" role="alert">{error}</p>
    : empty ? <div className="empty">没有符合条件的资料。</div> : <>{children}</>
}
export function Pager({ page, size, count, setPage }: {
  page: number; size: number; count: number; setPage: (n: number) => void
}) {
  return <div className="toolbar"><button disabled={!page} onClick={() => setPage(page-1)}>上一页</button>
    <span>第 {page+1} 页</span><button disabled={count < size} onClick={() => setPage(page+1)}>下一页</button></div>
}
