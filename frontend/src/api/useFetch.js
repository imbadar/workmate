import { useCallback, useEffect, useState } from 'react'
import { api } from './client'

// Loads data when a page opens. Returns { data, loading, error, reload }.
export function useFetch(path, params) {
  const [state, setState] = useState({ data: null, loading: true, error: null })
  const key = JSON.stringify(params ?? {})
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let cancelled = false // ignore the answer if the page was left before it arrived
    setState((s) => ({ ...s, loading: true, error: null }))
    api.get(path, params)
      .then((json) => { if (!cancelled) setState({ data: json, loading: false, error: null }) })
      .catch((error) => { if (!cancelled) setState({ data: null, loading: false, error }) })
    return () => { cancelled = true }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, key, version])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  return { ...state, reload }
}
