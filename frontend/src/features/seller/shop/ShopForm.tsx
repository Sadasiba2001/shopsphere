import { useState, type FormEvent } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, TextArea } from '../../../components/ui/Input'
import { Modal } from '../../../components/ui/Modal'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { createShop, updateMyShop, type ShopResult } from '../../../services/sellerShopService'
import type { Shop, ShopDetailsInput } from '../../../types'
import { FIELDS_LOCKED_AFTER_APPROVAL, SHOP_FIELDS, type ShopField } from './shopFields'

type ShopValues = Record<ShopField, string>
type ShopErrors = Partial<Record<ShopField, string>>

const FORM_ID = 'shop-form'
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const PHONE_PATTERN = /^\+?[0-9]{7,14}$/
const GST_PATTERN = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/
const POSTAL_PATTERN = /^[A-Za-z0-9][A-Za-z0-9 -]{2,9}$/
const COUNTRY_PATTERN = /^[A-Z]{2}$/

const MAX_LENGTHS: Record<ShopField, number> = {
  name: 150,
  description: 5000,
  business_email: 254,
  business_phone: 15,
  gst_number: 15,
  address: 255,
  city: 100,
  state: 100,
  postal_code: 10,
  country: 2,
}

function valuesFrom(shop: Shop | null): ShopValues {
  return Object.fromEntries(
    SHOP_FIELDS.map((field) => [field, shop ? String(shop[field] ?? '') : field === 'country' ? 'IN' : '']),
  ) as ShopValues
}

function normalize(field: ShopField, value: string): string {
  const trimmed = value.trim()
  if (field === 'gst_number' || field === 'country') {
    return trimmed.toUpperCase()
  }
  if (field === 'business_email') {
    return trimmed.toLowerCase()
  }
  return trimmed
}

function validate(values: ShopValues): ShopErrors {
  const errors: ShopErrors = {}
  const value = (field: ShopField) => normalize(field, values[field])
  if (!value('name')) {
    errors.name = 'Enter your shop name.'
  }
  if (value('business_email') && !EMAIL_PATTERN.test(value('business_email'))) {
    errors.business_email = 'Enter a valid email address, like sales@yourshop.com.'
  }
  if (value('business_phone') && !PHONE_PATTERN.test(value('business_phone'))) {
    errors.business_phone = 'Enter 7 to 14 digits, with an optional leading +.'
  }
  if (value('gst_number') && !GST_PATTERN.test(value('gst_number'))) {
    errors.gst_number = 'Enter a valid 15-character GST number, like 27ABCDE1234F1Z5.'
  }
  if (value('postal_code') && !POSTAL_PATTERN.test(value('postal_code'))) {
    errors.postal_code = 'Enter a valid postal code.'
  }
  if (!COUNTRY_PATTERN.test(value('country'))) {
    errors.country = 'Enter a two-letter country code, like IN.'
  }
  SHOP_FIELDS.forEach((field) => {
    if (!errors[field] && value(field).length > MAX_LENGTHS[field]) {
      errors[field] = `Keep this under ${MAX_LENGTHS[field]} characters.`
    }
  })
  return errors
}

interface ShopFormProps {
  shop: Shop | null
  dialogTitle?: string
  onSaved: (result: ShopResult) => void
  onCancel: () => void
}

export function ShopForm({ shop, dialogTitle, onSaved, onCancel }: ShopFormProps) {
  const [values, setValues] = useState<ShopValues>(() => valuesFrom(shop))
  const [errors, setErrors] = useState<ShopErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const lockedFields = shop?.approval_status === 'APPROVED' ? FIELDS_LOCKED_AFTER_APPROVAL : []

  const changes: ShopDetailsInput = {}
  SHOP_FIELDS.forEach((field) => {
    const value = normalize(field, values[field])
    if (lockedFields.includes(field)) {
      return
    }
    if (shop ? value !== String(shop[field] ?? '') : value !== '') {
      changes[field] = value
    }
  })
  const hasChanges = Object.keys(changes).length > 0

  const updateField = (field: ShopField, value: string) => {
    setValues((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: undefined }))
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const validationErrors = validate(values)
    setErrors(validationErrors)
    setFormError(null)
    if (Object.keys(validationErrors).length > 0 || !hasChanges) {
      return
    }
    setSaving(true)
    try {
      onSaved(shop ? await updateMyShop(changes) : await createShop(changes))
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      setErrors(Object.fromEntries(SHOP_FIELDS.map((field) => [field, fieldErrors[field]?.[0]])) as ShopErrors)
      setFormError(errorMessage(error))
      setSaving(false)
    }
  }

  const field = (name: ShopField) => ({
    label: '',
    value: values[name],
    error: errors[name],
    maxLength: MAX_LENGTHS[name],
    disabled: lockedFields.includes(name),
    onChange: (event: { target: { value: string } }) => updateField(name, event.target.value),
  })
  const lockedHelp = (name: ShopField, help?: string) =>
    lockedFields.includes(name) ? "This can't be changed after approval." : help

  const actions = (
    <>
      <Button variant="secondary" onClick={onCancel} disabled={saving}>
        Cancel
      </Button>
      <Button type="submit" form={FORM_ID} loading={saving} disabled={!hasChanges}>
        {shop ? 'Save changes' : 'Create shop'}
      </Button>
    </>
  )

  const form = (
    <form id={FORM_ID} onSubmit={handleSubmit} noValidate>
      <h3 className="form-section-title">About your shop</h3>
      <Input
        {...field('name')}
        label="Shop name"
        fieldWidth="medium"
        helperText={lockedHelp('name')}
        required
        autoFocus={!shop}
      />
      <TextArea
        {...field('description')}
        label="Description"
        rows={3}
        helperText={`Required before you submit. ${values.description.length}/${MAX_LENGTHS.description} characters`}
      />
      <h3 className="form-section-title">Business contact</h3>
      <div className="form-grid">
        <Input {...field('business_email')} label="Business email" type="email" autoComplete="email" />
        <Input
          {...field('business_phone')}
          label="Business phone"
          type="tel"
          autoComplete="tel"
          helperText="7 to 14 digits, with an optional leading +."
        />
        <Input
          {...field('gst_number')}
          label="GST number"
          helperText={lockedHelp('gst_number', 'Optional. 15 characters, like 27ABCDE1234F1Z5.')}
        />
      </div>
      <h3 className="form-section-title">Address</h3>
      <Input {...field('address')} label="Street address" autoComplete="street-address" />
      <div className="form-grid form-grid-compact">
        <Input {...field('city')} label="City" autoComplete="address-level2" />
        <Input {...field('state')} label="State" autoComplete="address-level1" />
        <Input {...field('postal_code')} label="Postal code" autoComplete="postal-code" />
        <Input
          {...field('country')}
          label="Country code"
          autoComplete="country"
          helperText="Two letters, like IN for India."
        />
      </div>
      {formError && (
        <div className="form-field">
          <Alert tone="error">{formError}</Alert>
        </div>
      )}
      {!dialogTitle && <div className="form-actions">{actions}</div>}
    </form>
  )

  return dialogTitle ? (
    <Modal title={dialogTitle} size="wide" onClose={onCancel} closeDisabled={saving} footer={actions}>
      {form}
    </Modal>
  ) : (
    form
  )
}
