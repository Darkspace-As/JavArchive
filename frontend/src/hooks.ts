import { useEffect, useState } from 'react'
import { api, errorText } from './api'
type Result<T> = {data: T | null; error: string; loading: boolean}
export function useData<T>(path: string, revision = 0): Result<T> {
  const [state, setState] = useState<{path: string; revision: number; result: Result<T>}>(
    {path, revision, result: {data: null, error: '', loading: true}})
  useEffect(() => {
    const controller = new AbortController()
    const update = (result: Result<T>) => {
      if (!controller.signal.aborted) setState({path, revision, result})
    }
    update({data: null, error: '', loading: true})
    api<T>(path, 'GET', undefined, false, controller.signal).then(data => {
      update({data, error: '', loading: false})
    }).catch(error => {
      update({data: null, error: errorText(error), loading: false})
    })
    return () => controller.abort()
  }, [path, revision])
  // Avoid briefly rendering the previous record on a route/filter change.
  return state.path === path && state.revision === revision
    ? state.result : {data: null, error: '', loading: true}
}
