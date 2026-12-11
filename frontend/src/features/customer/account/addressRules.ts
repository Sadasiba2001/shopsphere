import type { Address, AddressType } from '../../../types'

export const ADDRESS_TYPES: AddressType[] = ['HOME', 'WORK', 'OTHER']

export const ADDRESS_TYPE_LABELS: Record<AddressType, string> = {
  HOME: 'Home',
  WORK: 'Work',
  OTHER: 'Other',
}

export const DEFAULT_COUNTRY = 'IN'
export const COUNTRY_PATTERN = /^[A-Z]{2}$/
const INDIAN_PIN_PATTERN = /^[1-9][0-9]{5}$/
const POSTAL_CODE_PATTERN = /^[A-Z0-9][A-Z0-9 -]{1,8}[A-Z0-9]$/

export function postalCodeError(country: string, postalCode: string): string | undefined {
  if (country === DEFAULT_COUNTRY) {
    return INDIAN_PIN_PATTERN.test(postalCode) ? undefined : 'Enter a valid 6-digit PIN code.'
  }
  return POSTAL_CODE_PATTERN.test(postalCode)
    ? undefined
    : 'Enter a valid postal code: 3 to 10 letters, digits, spaces or hyphens.'
}

export function addressLines(
  address: Pick<Address, 'address_line1' | 'address_line2' | 'city' | 'state' | 'postal_code' | 'country'>,
): string[] {
  return [
    address.address_line1,
    address.address_line2,
    `${address.city}, ${address.state} ${address.postal_code}`,
    address.country === DEFAULT_COUNTRY ? 'India' : address.country,
  ].filter((line) => line.trim().length > 0)
}
