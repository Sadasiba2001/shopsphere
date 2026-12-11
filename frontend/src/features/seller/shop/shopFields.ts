import type { Shop, ShopDetailsInput } from '../../../types'

export type ShopField = keyof Required<ShopDetailsInput>

export const SHOP_FIELD_LABELS: Record<ShopField, string> = {
  name: 'Shop name',
  description: 'Description',
  business_email: 'Business email',
  business_phone: 'Business phone',
  gst_number: 'GST number',
  address: 'Address',
  city: 'City',
  state: 'State',
  postal_code: 'Postal code',
  country: 'Country code',
}

export const SHOP_FIELDS = Object.keys(SHOP_FIELD_LABELS) as ShopField[]

export const REQUIRED_FOR_SUBMISSION: ShopField[] = [
  'name',
  'description',
  'business_email',
  'business_phone',
  'address',
  'city',
  'state',
  'postal_code',
  'country',
]

export const FIELDS_LOCKED_AFTER_APPROVAL: ShopField[] = ['name', 'gst_number']

export const EDITABLE_STATUSES: Shop['approval_status'][] = ['DRAFT', 'REJECTED', 'APPROVED']

export function missingForSubmission(shop: Shop): ShopField[] {
  return REQUIRED_FOR_SUBMISSION.filter((field) => !String(shop[field] ?? '').trim())
}
