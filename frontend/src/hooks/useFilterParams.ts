import { useCallback } from 'react'
import { useSearchParams } from 'react-router-dom'

export type FilterChanges = Record<string, string | number | boolean | null | undefined>

export function useFilterParams() {
  const [searchParams, setSearchParams] = useSearchParams()

  const updateParams = useCallback(
    (changes: FilterChanges, options: { keepPage?: boolean } = {}) => {
      setSearchParams((current) => {
        const next = new URLSearchParams(current)
        Object.entries(changes).forEach(([key, value]) => {
          if (value === null || value === undefined || value === '' || (key === 'page' && value === 1)) {
            next.delete(key)
          } else {
            next.set(key, String(value))
          }
        })
        if (!options.keepPage && !('page' in changes)) {
          next.delete('page')
        }
        return next
      })
    },
    [setSearchParams],
  )

  const clearParams = useCallback(
    (keys: string[]) => updateParams(Object.fromEntries(keys.map((key) => [key, null]))),
    [updateParams],
  )

  return { searchParams, updateParams, clearParams }
}
