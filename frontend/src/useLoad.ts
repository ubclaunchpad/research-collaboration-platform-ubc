import { useCallback, useEffect, useState } from 'react'

// Loading / error / data state for one request, plus a retry.
export function useLoad<T>(load: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const run = useCallback(load, deps)

  const retry = useCallback(() => {
    setLoading(true)
    setError(null)
    run()
      .then(setData, (e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }, [run])

  useEffect(retry, [retry])
  return { data, error, loading, retry }
}
