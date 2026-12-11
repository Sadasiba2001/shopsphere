import type { OptionChoices } from '../types'
import { apiRequest } from './api'

let cachedChoices: Promise<OptionChoices> | null = null

export function getOptionChoices(): Promise<OptionChoices> {
  cachedChoices ??= apiRequest<OptionChoices>('/products/option-choices/', { auth: false }).then(
    (response) => response.data,
    (error: unknown) => {
      cachedChoices = null
      throw error
    },
  )
  return cachedChoices
}
