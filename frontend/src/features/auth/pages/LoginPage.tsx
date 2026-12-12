import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'

import { APP_NAME } from '../../../config/brand'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { PasswordInput } from '../../../components/ui/PasswordInput'
import { useAuth } from '../../../hooks/useAuth'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { canVisit, homePathFor } from '../../../utils/homePath'
import { GoogleAuthOption } from '../components/GoogleAuthOption'

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

interface LoginLocationState {
  from?: { pathname: string; search?: string }
  notice?: string
}

interface LoginErrors {
  email?: string
  password?: string
}

function validate(email: string, password: string): LoginErrors {
  const errors: LoginErrors = {}
  if (!email.trim()) {
    errors.email = 'Enter your email address.'
  } else if (!EMAIL_PATTERN.test(email.trim())) {
    errors.email = 'Enter a valid email address, like name@example.com.'
  }
  if (!password) {
    errors.password = 'Enter your password.'
  }
  return errors
}

export function LoginPage() {
  const { status, user, sessionExpired, login } = useAuth()
  const location = useLocation()
  const locationState = (location.state ?? {}) as LoginLocationState
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState<LoginErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  if (status === 'loading') {
    return <PageLoader fullPage />
  }

  if (status === 'authenticated' && user) {
    const from = locationState.from
    const destination =
      from && canVisit(user.role, from.pathname) ? `${from.pathname}${from.search ?? ''}` : homePathFor(user.role)
    return <Navigate to={destination} replace />
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const validationErrors = validate(email, password)
    setErrors(validationErrors)
    setFormError(null)
    if (Object.keys(validationErrors).length > 0) {
      return
    }
    setSubmitting(true)
    try {
      await login(email.trim(), password)
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      setErrors({ email: fieldErrors.email?.[0], password: fieldErrors.password?.[0] })
      setFormError(errorMessage(error))
      setSubmitting(false)
    }
  }

  const notice = locationState.notice ?? (sessionExpired ? 'Your session has expired. Please sign in again.' : null)

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h1 className="section-title">Sign in to {APP_NAME}</h1>
        </div>
      </div>
      <form onSubmit={handleSubmit} noValidate>
        {notice && !formError && (
          <div className="form-field">
            <Alert tone="info">{notice}</Alert>
          </div>
        )}
        <Input
          label="Email"
          type="email"
          value={email}
          onChange={(event) => {
            setEmail(event.target.value)
            setErrors((current) => ({ ...current, email: undefined }))
          }}
          error={errors.email}
          autoComplete="email"
          autoFocus
          required
        />
        <PasswordInput
          label="Password"
          value={password}
          onChange={(event) => {
            setPassword(event.target.value)
            setErrors((current) => ({ ...current, password: undefined }))
          }}
          error={errors.password}
          autoComplete="current-password"
          required
        />
        {formError && (
          <div className="form-field">
            <Alert tone="error">{formError}</Alert>
          </div>
        )}
        <div className="form-field auth-link-row">
          <Link to="/forgot-password">Forgot your password?</Link>
        </div>
        <Button type="submit" loading={submitting} className="btn-block">
          Sign in
        </Button>
      </form>
      <GoogleAuthOption text="signin_with" />
      <p className="auth-footer">
        New to {APP_NAME}?{' '}
        <Link to="/register" state={locationState.from ? { from: locationState.from } : undefined}>
          Create an account
        </Link>
      </p>
      <p className="auth-footer">
        Want to sell on {APP_NAME}? <Link to="/register/seller">Create a seller account</Link>
      </p>
    </div>
  )
}
