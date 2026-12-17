import { useState } from 'react'

// Wraps a button action: tracks "busy" and keeps the last error to show.
export function useAction(action) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  async function run(...args) {
    setBusy(true)
    setError(null)
    try {
      return await action(...args)
    } catch (err) {
      setError(err)
      return undefined
    } finally {
      setBusy(false)
    }
  }
  return { run, busy, error }
}
