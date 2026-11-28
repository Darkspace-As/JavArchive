import { useEffect, useState } from 'react'
import { api, errorText } from './api'
export function useData<T>(path: string, revision = 0) {
  const [state, setState] = useState<{data: T | null; error: string; loading: boolean}>(
    {data: null, error: '', loading: true})
  useEffect(() => {
    let active = true
    setState({data: null, error: '', loading: true})
    api<T>(path).then(data => {
      if (active) setState({data, error: '', loading: false})
    }).catch(error => {
      if (active) setState({data: null, error: errorText(error), loading: false})
    })
    return () => { active = false }
  }, [path, revision])
  return state
}
