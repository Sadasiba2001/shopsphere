import { useState, type FormEvent } from 'react'

import { Alert } from '../../components/ui/Alert'
import { Button } from '../../components/ui/Button'
import { Input } from '../../components/ui/Input'
import { errorMessage, fieldErrorsOf } from '../../services/api'
import { updateProfile } from '../../services/authService'
import type { ProfileChanges, User } from '../../types'

type ProfileField = 'first_name' | 'last_name' | 'phone'
type ProfileValues = Record<ProfileField, string>
type ProfileErrors = Partial<Record<ProfileField, string>>

const PROFILE_FIELDS: ProfileField[] = ['first_name', 'last_name', 'phone']
const NAME_MAX_LENGTH = 100
const PHONE_PATTERN = /^\+?[0-9]{7,14}$/

function valuesFrom(user: User): ProfileValues {
  return { first_name: user.first_name, last_name: user.last_name, phone: user.phone }
}

function validate(values: ProfileValues, phoneRequired: boolean): ProfileErrors {
  const errors: ProfileErrors = {}
  if (!values.first_name.trim()) {
    errors.first_name = 'Enter your first name.'
  } else if (values.first_name.trim().length > NAME_MAX_LENGTH) {
    errors.first_name = `Keep your first name under ${NAME_MAX_LENGTH} characters.`
  }
  if (values.last_name.trim().length > NAME_MAX_LENGTH) {
    errors.last_name = `Keep your last name under ${NAME_MAX_LENGTH} characters.`
  }
  if (phoneRequired && !values.phone.trim()) {
    errors.phone = 'Enter your phone number. Sellers must keep one on their account.'
  } else if (values.phone.trim() && !PHONE_PATTERN.test(values.phone.trim())) {
    errors.phone = 'Enter 7 to 14 digits, with an optional leading +.'
  }
  return errors
}

function changesBetween(values: ProfileValues, user: User): ProfileChanges {
  const changes: ProfileChanges = {}
  PROFILE_FIELDS.forEach((field) => {
    const value = values[field].trim()
    if (value !== user[field]) {
      changes[field] = value
    }
  })
  return changes
}

interface ProfileFormProps {
  user: User
  onSaved: (user: User) => void
  phoneRequired?: boolean
}

export function ProfileForm({ user, onSaved, phoneRequired = false }: ProfileFormProps) {
  const [values, setValues] = useState<ProfileValues>(() => valuesFrom(user))
  const [errors, setErrors] = useState<ProfileErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const changes = changesBetween(values, user)
  const hasChanges = Object.keys(changes).length > 0

  const updateField = (field: ProfileField, value: string) => {
    setValues((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: undefined }))
    setSuccess(null)
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const validationErrors = validate(values, phoneRequired)
    setErrors(validationErrors)
    setFormError(null)
    setSuccess(null)
    if (Object.keys(validationErrors).length > 0 || !hasChanges) {
      return
    }
    setSaving(true)
    try {
      const updatedUser = await updateProfile(changes)
      onSaved(updatedUser)
      setValues(valuesFrom(updatedUser))
      setSuccess('Your profile has been updated.')
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      setErrors({
        first_name: fieldErrors.first_name?.[0],
        last_name: fieldErrors.last_name?.[0],
        phone: fieldErrors.phone?.[0],
      })
      setFormError(errorMessage(error))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <div className="form-grid">
        <Input
          label="First name"
          value={values.first_name}
          onChange={(event) => updateField('first_name', event.target.value)}
          error={errors.first_name}
          autoComplete="given-name"
          maxLength={NAME_MAX_LENGTH}
          required
        />
        <Input
          label="Last name"
          value={values.last_name}
          onChange={(event) => updateField('last_name', event.target.value)}
          error={errors.last_name}
          autoComplete="family-name"
          maxLength={NAME_MAX_LENGTH}
        />
      </div>
      <Input
        label="Phone"
        fieldWidth="short"
        type="tel"
        value={values.phone}
        onChange={(event) => updateField('phone', event.target.value)}
        error={errors.phone}
        helperText={`${phoneRequired ? 'Required.' : 'Optional.'} 7 to 14 digits, with an optional leading +.`}
        required={phoneRequired}
        autoComplete="tel"
        maxLength={15}
      />
      {formError && (
        <div className="form-field">
          <Alert tone="error">{formError}</Alert>
        </div>
      )}
      {success && (
        <div className="form-field">
          <Alert tone="success" onDismiss={() => setSuccess(null)}>
            {success}
          </Alert>
        </div>
      )}
      <div className="form-actions">
        <Button type="submit" loading={saving} disabled={!hasChanges}>
          Save changes
        </Button>
      </div>
    </form>
  )
}
