import { useState, type FormEvent } from 'react'

import { Alert } from '../../components/ui/Alert'
import { Button } from '../../components/ui/Button'
import { PasswordInput } from '../../components/ui/PasswordInput'
import { errorMessage, fieldErrorsOf } from '../../services/api'
import { changePassword } from '../../services/authService'

type PasswordField = 'current_password' | 'new_password' | 'confirm_password'
type PasswordValues = Record<PasswordField, string>
type PasswordErrors = Partial<Record<PasswordField, string>>

const MIN_PASSWORD_LENGTH = 8
const EMPTY_VALUES: PasswordValues = { current_password: '', new_password: '', confirm_password: '' }

function validate(values: PasswordValues): PasswordErrors {
  const errors: PasswordErrors = {}
  if (!values.current_password) {
    errors.current_password = 'Enter your current password.'
  }
  if (!values.new_password) {
    errors.new_password = 'Enter a new password.'
  } else if (values.new_password.length < MIN_PASSWORD_LENGTH) {
    errors.new_password = `Use at least ${MIN_PASSWORD_LENGTH} characters.`
  } else if (values.new_password === values.current_password) {
    errors.new_password = 'Choose a password that is different from your current one.'
  }
  if (values.confirm_password !== values.new_password) {
    errors.confirm_password = "The passwords don't match."
  }
  return errors
}

interface ChangePasswordFormProps {
  onChanged: (message: string) => void
}

export function ChangePasswordForm({ onChanged }: ChangePasswordFormProps) {
  const [values, setValues] = useState<PasswordValues>(EMPTY_VALUES)
  const [errors, setErrors] = useState<PasswordErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  const updateField = (field: PasswordField, value: string) => {
    setValues((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: undefined }))
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const validationErrors = validate(values)
    setErrors(validationErrors)
    setFormError(null)
    if (Object.keys(validationErrors).length > 0) {
      return
    }
    setSaving(true)
    try {
      const message = await changePassword({
        current_password: values.current_password,
        new_password: values.new_password,
      })
      onChanged(message)
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      setErrors({
        current_password: fieldErrors.current_password?.[0],
        new_password: fieldErrors.new_password?.join(' '),
      })
      setFormError(errorMessage(error))
      setSaving(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} noValidate>
      <PasswordInput
        label="Current password"
        value={values.current_password}
        onChange={(event) => updateField('current_password', event.target.value)}
        error={errors.current_password}
        autoComplete="current-password"
        required
      />
      <div className="form-grid">
        <PasswordInput
          label="New password"
          value={values.new_password}
          onChange={(event) => updateField('new_password', event.target.value)}
          error={errors.new_password}
          helperText={`At least ${MIN_PASSWORD_LENGTH} characters. Avoid common or all-number passwords.`}
          autoComplete="new-password"
          maxLength={128}
          required
        />
        <PasswordInput
          label="Confirm new password"
          value={values.confirm_password}
          onChange={(event) => updateField('confirm_password', event.target.value)}
          error={errors.confirm_password}
          autoComplete="new-password"
          maxLength={128}
          required
        />
      </div>
      {formError && (
        <div className="form-field">
          <Alert tone="error">{formError}</Alert>
        </div>
      )}
      <div className="form-actions">
        <Button type="submit" loading={saving}>
          Change password
        </Button>
      </div>
    </form>
  )
}
