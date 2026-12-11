const AMOUNT_PATTERN = /^\d{1,10}(\.\d{1,2})?$/

export function isAmount(value: string): boolean {
  return AMOUNT_PATTERN.test(value)
}

export function isPositiveAmount(value: string): boolean {
  return isAmount(value) && Number(value) > 0
}
