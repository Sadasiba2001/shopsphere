export function parsePage(value: string | null): number {
  const page = Number(value)
  return Number.isInteger(page) && page > 0 ? page : 1
}

export function parseId(value: string | null | undefined): number | undefined {
  const id = Number(value)
  return value && Number.isInteger(id) && id > 0 ? id : undefined
}

export function parseBoolean(value: string | null): boolean | undefined {
  if (value === 'true') {
    return true
  }
  if (value === 'false') {
    return false
  }
  return undefined
}

export function parseOption<T extends string>(value: string | null, options: readonly T[]): T | undefined {
  return value !== null && (options as readonly string[]).includes(value) ? (value as T) : undefined
}

export interface SortOption<T extends string = string> {
  value: T
  label: string
}

export function parseOrdering<T extends string>(
  value: string | null,
  options: readonly SortOption<T>[],
): T | undefined {
  return options.find((option) => option.value === value)?.value
}

export function parseText(value: string | null): string | undefined {
  const text = value?.trim()
  return text ? text : undefined
}
