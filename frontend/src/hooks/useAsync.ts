import { useCallback, useEffect, useState } from 'react'

import { ApiError, errorMessage } from '../services/api'

interface AsyncResult<T> {
  load: () => Promise<T>
  attempt: number
  data: T | null
  error: ApiError | null
}

export interface AsyncState<T> {
  data: T | null
  error: string | null
  errorStatus: number | null
  loading: boolean
  reload: () => void
  setData: (data: T) => void
}

export function useAsync<T>(load: () => Promise<T>): AsyncState<T> {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState<AsyncResult<T> | null>(null)

  useEffect(() => {
    let active = true
    load().then(
      (data) => {
        if (active) {
          setResult({ load, attempt, data, error: null })
        }
      },
      (error: unknown) => {
        if (active) {
          const apiError = error instanceof ApiError ? error : new ApiError(0, errorMessage(error))
          setResult({ load, attempt, data: null, error: apiError })
        }
      },
    )
    return () => {
      active = false
    }
  }, [load, attempt])

  const reload = useCallback(() => setAttempt((current) => current + 1), [])
  const setData = useCallback((data: T) => setResult({ load, attempt, data, error: null }), [load, attempt])

  const settled = result !== null && result.load === load && result.attempt === attempt
  return {
    data: settled ? result.data : null,
    error: settled && result.error ? result.error.message : null,
    errorStatus: settled && result.error ? result.error.status : null,
    loading: !settled,
    reload,
    setData,
  }
}
