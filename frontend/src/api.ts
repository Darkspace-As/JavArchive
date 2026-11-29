export type Kind = 'people' | 'studios' | 'publishers' | 'series' | 'tags' | 'sources'
export const kinds: Record<Kind, string> = {
  people: '人员', studios: '制作商', publishers: '发行商',
  series: '系列', tags: '分类标签', sources: '资料来源',
}
export type Ref = { id: string; name: string; created_at: string }
export type WorkInput = {
  namespace: string; identifier: string; title: string; release_date: string | null;
  duration_minutes: number | null; description: string | null; studio_id: string | null;
  publisher_id: string | null; series_id: string | null; source_id: string | null;
  source_reference: string | null; people_ids: string[]; tag_ids: string[];
}
export type Work = WorkInput & {
  id: string; archived: boolean; created_at: string; updated_at: string
}
export type History = { id: string; action: string; snapshot: Work; created_at: string }
export type Identity = { username: string }

export async function api<T>(path: string, method = 'GET', body?: unknown, csv = false, signal?: AbortSignal): Promise<T> {
  const res = await fetch('/api/v1' + path, {
    method, credentials: 'same-origin', cache: 'no-store', signal,
    headers: body === undefined ? {} : { 'Content-Type': csv ? 'text/csv' : 'application/json' },
    body: body === undefined ? undefined : csv ? String(body) : JSON.stringify(body),
  })
  if (!signal?.aborted && res.status === 401 && path !== '/auth/login' && path !== '/auth/me') {
    window.dispatchEvent(new Event('session-expired'))
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null)
    throw new Error(typeof data?.detail === 'string' ? data.detail : '请求失败 (' + res.status + ')')
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}
export const errorText = (error: unknown) => error instanceof Error ? error.message : String(error)
export const query = (values: Record<string, string | number | boolean>) =>
  '?' + new URLSearchParams(Object.entries(values).map(([k,v]) => [k,String(v)])).toString()
export async function download(path: string, name: string) {
  const res = await fetch('/api/v1' + path, { credentials: 'same-origin', cache: 'no-store' })
  if (res.status === 401) window.dispatchEvent(new Event('session-expired'))
  if (!res.ok) throw new Error('导出失败 (' + res.status + ')')
  const url = URL.createObjectURL(await res.blob())
  const link = document.createElement('a')
  link.href = url; link.download = name
  document.body.appendChild(link); link.click(); link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
