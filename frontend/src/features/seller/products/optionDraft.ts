import type { ProductOptionInput } from '../../../types'
import { optionKey } from '../../../utils/productOptions'

const MAX_STOCK_QUANTITY = 1_000_000

export interface OptionDraft {
  sizes: string[]
  colors: string[]
  stock: Record<string, string>
  excluded: string[]
}

export interface DraftRow {
  key: string
  size: string
  color: string
  stock: string
}

export const EMPTY_OPTION_DRAFT: OptionDraft = { sizes: [], colors: [], stock: {}, excluded: [] }

export function draftRows(draft: OptionDraft, existingKeys: string[] = []): DraftRow[] {
  if (draft.sizes.length === 0 && draft.colors.length === 0) {
    return []
  }
  const colors = draft.colors.length > 0 ? draft.colors : ['']
  const sizes = draft.sizes.length > 0 ? draft.sizes : ['']
  return colors
    .flatMap((color) => sizes.map((size) => ({ size, color, key: optionKey({ size, color }) })))
    .filter(({ key }) => !draft.excluded.includes(key) && !existingKeys.includes(key))
    .map((row) => ({ ...row, stock: draft.stock[row.key] ?? '0' }))
}

export function draftProblem(rows: DraftRow[]): string | null {
  if (rows.length === 0) {
    return 'Choose at least one new size or colour.'
  }
  const isValid = (stock: string) => /^\d+$/.test(stock.trim()) && Number(stock) <= MAX_STOCK_QUANTITY
  return rows.every((row) => isValid(row.stock))
    ? null
    : `Enter each stock as a whole number from 0 to ${MAX_STOCK_QUANTITY.toLocaleString('en-IN')}.`
}

export function optionInputs(rows: DraftRow[]): ProductOptionInput[] {
  return rows.map(({ size, color, stock }) => ({ size, color, initial_quantity: Number(stock) }))
}
