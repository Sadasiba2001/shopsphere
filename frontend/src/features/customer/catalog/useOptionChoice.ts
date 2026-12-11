import { useState } from 'react'

import type { ProductOption } from '../../../types'
import { optionsFor } from '../../../utils/productOptions'

export interface OptionChoice {
  size: string
  color: string
}

const NO_OPTIONS: ProductOption[] = []

function onlyValue(values: string[]): string {
  const unique = new Set(values)
  return unique.size === 1 ? values[0] : ''
}

export function useOptionChoice(options: ProductOption[] = NO_OPTIONS) {
  const [chosen, setChosen] = useState<OptionChoice>({ size: '', color: '' })
  const choice = {
    color: chosen.color || onlyValue(options.map((option) => option.color)),
    size: chosen.size || onlyValue(options.map((option) => option.size)),
  }

  const choose = (change: Partial<OptionChoice>) => {
    const next = { ...choice, ...change }
    const exists = optionsFor(options, next).length > 0
    setChosen(exists || !change.color ? next : { ...next, size: '' })
  }

  return { choice, choose, selected: optionsFor(options, choice)[0] ?? null }
}

export function missingChoice(options: ProductOption[], choice: OptionChoice): string {
  const missing = [
    !choice.color && options.some((option) => option.color) && 'colour',
    !choice.size && options.some((option) => option.size) && 'size',
  ].filter(Boolean)
  return `Choose a ${missing.join(' and ')} first.`
}
