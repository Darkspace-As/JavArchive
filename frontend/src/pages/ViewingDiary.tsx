import { useState } from 'react'
import { api, errorText, query } from '../api'
import { State, Pager } from '../components'
import { useData } from '../hooks'
import { useT } from '../i18n'

type Viewing = { id: string; viewed_on: string }
type ViewingPage = { count: number; last_viewed_on: string | null; items: Viewing[] }
function localDate() {
  const d = new Date()
  return [d.getFullYear(), String(d.getMonth()+1).padStart(2,'0'), String(d.getDate()).padStart(2,'0')].join('-')
}

export function ViewingDiary({ workId }: { workId: string }) {
  const t = useT()
  const [date, setDate] = useState(localDate)
  const [pending, setPending] = useState<Viewing | null>(null)
  const [page, setPage] = useState(0)
  const [revision, refresh] = useState(0)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const size = 20
  const path = '/personal/works/'+workId+'/viewings'
  const state = useData<ViewingPage>(path+query({limit:size,offset:page*size}),revision)
  async function add() {
    if (!date || busy) return
    setBusy(true); setError('')
    try {
      // Keep the same key for an uncertain retry; changing date is explicit.
      const entry = pending?.viewed_on === date ? pending : { id:crypto.randomUUID(), viewed_on:date }
      setPending(entry)
      await api(path+'/'+entry.id,'PUT',{viewed_on:entry.viewed_on})
      setPending(null); setPage(0); refresh(n=>n+1)
    } catch(e) { setError(errorText(e)) } finally { setBusy(false) }
  }
  async function remove(entry: Viewing) {
    if (busy || !window.confirm(t('删除这条观看记录？'))) return
    setBusy(true); setError('')
    try {
      await api(path+'/'+entry.id,'DELETE')
      setPage(0); refresh(n=>n+1)
    } catch(e) { setError(errorText(e)) } finally { setBusy(false) }
  }
  return <section>
    <h3>{t('观看日记')}</h3>
    <State loading={state.loading} error={state.error}>
      {state.data && <>
        <div className="toolbar">
          <span className="chip">{t('观看次数')} {state.data.count}</span>
          <span className="chip">{t('最近观看日期')} {state.data.last_viewed_on??'—'}</span>
        </div>
        {state.data.items.map(entry=><div className="refrow" key={entry.id}>
          <time dateTime={entry.viewed_on}>{entry.viewed_on}</time>
          <button type="button" disabled={busy} onClick={()=>void remove(entry)}>{t('删除')}</button>
        </div>)}
        <Pager page={page} size={size} count={state.data.items.length} setPage={setPage}/>
      </>}
    </State>
    <form className="toolbar" onSubmit={e=>{e.preventDefault();void add()}}>
      <label>{t('观看日期')}<input type="date" required disabled={busy} value={date}
        onChange={e=>{setDate(e.target.value);setPending(null)}}/></label>
      <button type="submit" disabled={busy||!date}>{t('添加观看记录')}</button>
    </form>
    {error&&<p role="alert" className="error">{error}</p>}
  </section>
}
