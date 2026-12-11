import { useState, type FormEvent } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input, Select } from '../../../components/ui/Input'
import { Modal } from '../../../components/ui/Modal'
import { createAddress, updateAddress, type AddressResult } from '../../../services/addressService'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import type { Address, AddressInput, AddressType } from '../../../types'
import { PHONE_PATTERN } from '../../auth/passwordRules'
import { ADDRESS_TYPE_LABELS, ADDRESS_TYPES, COUNTRY_PATTERN, DEFAULT_COUNTRY, postalCodeError } from './addressRules'

type AddressField =
  | 'full_name'
  | 'phone'
  | 'address_line1'
  | 'address_line2'
  | 'city'
  | 'state'
  | 'postal_code'
  | 'country'
  | 'address_type'
type AddressValues = Record<AddressField, string>
type AddressErrors = Partial<Record<AddressField, string>>

const FORM_ID = 'address-form'
const TEXT_FIELDS: AddressField[] = [
  'full_name',
  'phone',
  'address_line1',
  'address_line2',
  'city',
  'state',
  'postal_code',
  'country',
  'address_type',
]
const REQUIRED_MESSAGES: Partial<Record<AddressField, string>> = {
  full_name: 'Enter the full name of the person receiving the delivery.',
  phone: 'Enter a phone number for the delivery.',
  address_line1: 'Enter the house number and street.',
  city: 'Enter the city.',
  state: 'Enter the state.',
  postal_code: 'Enter the PIN or postal code.',
}

function initialValues(address: Address | null, defaultName: string): AddressValues {
  if (!address) {
    return {
      full_name: defaultName,
      phone: '',
      address_line1: '',
      address_line2: '',
      city: '',
      state: '',
      postal_code: '',
      country: DEFAULT_COUNTRY,
      address_type: 'HOME',
    }
  }
  return {
    full_name: address.full_name,
    phone: address.phone,
    address_line1: address.address_line1,
    address_line2: address.address_line2,
    city: address.city,
    state: address.state,
    postal_code: address.postal_code,
    country: address.country,
    address_type: address.address_type,
  }
}

function normalize(values: AddressValues): AddressValues {
  const trimmed = Object.fromEntries(TEXT_FIELDS.map((field) => [field, values[field].trim()])) as AddressValues
  return {
    ...trimmed,
    postal_code: trimmed.postal_code.toUpperCase(),
    country: trimmed.country.toUpperCase(),
  }
}

function validate(values: AddressValues): AddressErrors {
  const errors: AddressErrors = {}
  Object.entries(REQUIRED_MESSAGES).forEach(([field, message]) => {
    if (!values[field as AddressField]) {
      errors[field as AddressField] = message
    }
  })
  if (values.phone && !PHONE_PATTERN.test(values.phone)) {
    errors.phone = 'Enter 7 to 14 digits, with an optional leading +.'
  }
  if (!COUNTRY_PATTERN.test(values.country)) {
    errors.country = 'Enter a two-letter country code, for example IN.'
  } else if (values.postal_code) {
    const postalError = postalCodeError(values.country, values.postal_code)
    if (postalError) {
      errors.postal_code = postalError
    }
  }
  return errors
}

interface AddressFormDialogProps {
  address: Address | null
  defaultName?: string
  isFirstAddress?: boolean
  onSaved: (result: AddressResult) => void
  onClose: () => void
}

export function AddressFormDialog({
  address,
  defaultName = '',
  isFirstAddress = false,
  onSaved,
  onClose,
}: AddressFormDialogProps) {
  const [values, setValues] = useState<AddressValues>(() => initialValues(address, defaultName))
  const [makeDefault, setMakeDefault] = useState(false)
  const [errors, setErrors] = useState<AddressErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const updateField = (field: AddressField, value: string) => {
    setValues((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: undefined }))
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const normalized = normalize(values)
    const validationErrors = validate(normalized)
    setErrors(validationErrors)
    setFormError(null)
    if (Object.keys(validationErrors).length > 0) {
      return
    }
    setSaving(true)
    try {
      if (address) {
        const original = initialValues(address, '')
        const changes = Object.fromEntries(
          TEXT_FIELDS.filter((field) => normalized[field] !== original[field]).map((field) => [field, normalized[field]]),
        ) as AddressInput
        if (Object.keys(changes).length === 0) {
          onClose()
          return
        }
        onSaved(await updateAddress(address.id, changes))
      } else {
        onSaved(
          await createAddress({
            ...normalized,
            address_type: normalized.address_type as AddressType,
            is_default: makeDefault,
          }),
        )
      }
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      setErrors(Object.fromEntries(TEXT_FIELDS.map((field) => [field, fieldErrors[field]?.[0]])) as AddressErrors)
      setFormError(errorMessage(error))
      setSaving(false)
    }
  }

  const isIndia = values.country.trim().toUpperCase() === DEFAULT_COUNTRY

  return (
    <Modal
      title={address ? 'Edit address' : 'Add a new address'}
      onClose={onClose}
      closeDisabled={saving}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button type="submit" form={FORM_ID} loading={saving}>
            {address ? 'Save address' : 'Add address'}
          </Button>
        </>
      }
    >
      <form id={FORM_ID} onSubmit={handleSubmit} noValidate>
        <div className="form-grid">
          <Input
            label="Full name"
            value={values.full_name}
            onChange={(event) => updateField('full_name', event.target.value)}
            error={errors.full_name}
            autoComplete="name"
            maxLength={150}
            autoFocus
            required
          />
          <Input
            label="Phone"
            type="tel"
            value={values.phone}
            onChange={(event) => updateField('phone', event.target.value)}
            error={errors.phone}
            helperText="7 to 14 digits, with an optional leading +."
            autoComplete="tel"
            maxLength={15}
            required
          />
        </div>
        <Input
          label="Address line 1"
          value={values.address_line1}
          onChange={(event) => updateField('address_line1', event.target.value)}
          error={errors.address_line1}
          placeholder="House number, building, street"
          autoComplete="address-line1"
          maxLength={255}
          required
        />
        <Input
          label="Address line 2 (optional)"
          value={values.address_line2}
          onChange={(event) => updateField('address_line2', event.target.value)}
          error={errors.address_line2}
          placeholder="Area, landmark"
          autoComplete="address-line2"
          maxLength={255}
        />
        <div className="form-grid form-grid-pair">
          <Input
            label="City"
            value={values.city}
            onChange={(event) => updateField('city', event.target.value)}
            error={errors.city}
            autoComplete="address-level2"
            maxLength={100}
            required
          />
          <Input
            label="State"
            value={values.state}
            onChange={(event) => updateField('state', event.target.value)}
            error={errors.state}
            autoComplete="address-level1"
            maxLength={100}
            required
          />
          <Input
            label={isIndia ? 'PIN code' : 'Postal code'}
            value={values.postal_code}
            onChange={(event) => updateField('postal_code', event.target.value)}
            error={errors.postal_code}
            inputMode={isIndia ? 'numeric' : 'text'}
            autoComplete="postal-code"
            maxLength={10}
            required
          />
          <Input
            label="Country code"
            value={values.country}
            onChange={(event) => updateField('country', event.target.value)}
            error={errors.country}
            helperText="Two letters, for example IN."
            autoComplete="country"
            maxLength={2}
            required
          />
        </div>
        <Select
          label="Address type"
          fieldWidth="short"
          value={values.address_type}
          onChange={(event) => updateField('address_type', event.target.value)}
          error={errors.address_type}
        >
          {ADDRESS_TYPES.map((type) => (
            <option key={type} value={type}>
              {ADDRESS_TYPE_LABELS[type]}
            </option>
          ))}
        </Select>
        {!address &&
          (isFirstAddress ? (
            <p className="helper-text form-field">This will be your default address.</p>
          ) : (
            <div className="form-field checkbox-field">
              <input
                id="address-make-default"
                type="checkbox"
                checked={makeDefault}
                onChange={(event) => setMakeDefault(event.target.checked)}
              />
              <label htmlFor="address-make-default">Make this my default address</label>
            </div>
          ))}
        {formError && <Alert tone="error">{formError}</Alert>}
      </form>
    </Modal>
  )
}
