import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { PasswordInput } from '../../../components/ui/PasswordInput'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { resetPassword } from '../../../services/authService'
import { PASSWORD_HELP, PASSWORD_MAX_LENGTH, passwordError } from '../passwordRules'

interface ResetErrors {
  new_password?: string
  confirm_password?: string
}

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const uid = searchParams.get('uid') ?? ''
  const token = searchParams.get('token') ?? ''
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [errors, setErrors] = useState<ResetErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [linkInvalid, setLinkInvalid] = useState(!uid || !token)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const validationErrors: ResetErrors = {
      new_password: passwordError(password),
      confirm_password: confirmPassword !== password ? "The passwords don't match." : undefined,
    }
    setErrors(validationErrors)
    setFormError(null)
    if (validationErrors.new_password || validationErrors.confirm_password) {
      return
    }
    setSubmitting(true)
    try {
      const message = await resetPassword({ uid, token, new_password: password })
      navigate('/login', { replace: true, state: { notice: `${message} Sign in with your new password.` } })
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      if (fieldErrors.token || fieldErrors.uid) {
        setLinkInvalid(true)
      } else {
        setErrors({ new_password: fieldErrors.new_password?.join(' ') })
        setFormError(errorMessage(error))
      }
      setSubmitting(false)
    }
  }

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h1 className="section-title">Choose a new password</h1>
        </div>
      </div>
      {linkInvalid ? (
        <Alert
          tone="error"
          title="This reset link isn't valid"
          action={
            <Link to="/forgot-password" className="btn btn-secondary">
              Request a new link
            </Link>
          }
        >
          The link is incomplete, has already been used, or has expired.
        </Alert>
      ) : (
        <form onSubmit={handleSubmit} noValidate>
          <PasswordInput
            label="New password"
            value={password}
            onChange={(event) => {
              setPassword(event.target.value)
              setErrors((current) => ({ ...current, new_password: undefined }))
            }}
            error={errors.new_password}
            helperText={PASSWORD_HELP}
            autoComplete="new-password"
            maxLength={PASSWORD_MAX_LENGTH}
            autoFocus
            required
          />
          <PasswordInput
            label="Confirm new password"
            value={confirmPassword}
            onChange={(event) => {
              setConfirmPassword(event.target.value)
              setErrors((current) => ({ ...current, confirm_password: undefined }))
            }}
            error={errors.confirm_password}
            autoComplete="new-password"
            maxLength={PASSWORD_MAX_LENGTH}
            required
          />
          {formError && (
            <div className="form-field">
              <Alert tone="error">{formError}</Alert>
            </div>
          )}
          <Button type="submit" loading={submitting} className="btn-block">
            Save new password
          </Button>
        </form>
      )}
      <p className="auth-footer">
        <Link to="/login">Back to sign in</Link>
      </p>
    </div>
  )
}
