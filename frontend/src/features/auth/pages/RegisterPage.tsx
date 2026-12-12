import { useState, type FormEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'

import { APP_NAME } from '../../../config/brand'
import { Icon } from '../../../components/common/Icon'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { useAuth } from '../../../hooks/useAuth'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { registerCustomer, registerSeller } from '../../../services/authService'
import type { Role, User } from '../../../types'
import { canVisit, homePathFor } from '../../../utils/homePath'
import { InfoTooltip } from '../components/InfoTooltip'
import { GoogleAuthOption } from '../components/GoogleAuthOption'
import {
  EMAIL_PATTERN,
  MIN_PASSWORD_LENGTH,
  PASSWORD_MAX_LENGTH,
  passwordError,
  PHONE_PATTERN,
} from '../passwordRules'

type RegisterField = 'first_name' | 'last_name' | 'email' | 'phone' | 'password' | 'confirm_password'
type RegisterValues = Record<RegisterField, string>
type RegisterErrors = Partial<Record<RegisterField, string>>

const EMPTY_VALUES: RegisterValues = {
  first_name: '',
  last_name: '',
  email: '',
  phone: '',
  password: '',
  confirm_password: '',
}
const NAME_MAX_LENGTH = 100
const PASSWORD_HINT = `${MIN_PASSWORD_LENGTH}+ characters, not only numbers.`

const NAME_TIP = (
  <>
    <p className="info-tooltip-title">How to enter your name</p>
    <ul className="info-tooltip-list">
      <li>
        <strong>Barsha Sahu</strong> → First: Barsha, Last: Sahu
      </li>
      <li>
        <strong>Middle name</strong> → First: Barsha Kumari
      </li>
      <li>
        <strong>One name only</strong> → First name, leave Last empty
      </li>
    </ul>
  </>
)

// Mirrors the checks that actually run: passwordError() here, and Django's default
// password validators on the server (minimum length, common, numeric-only, similar to your details).
const PASSWORD_TIP = (
  <>
    <p className="info-tooltip-title">Your password must</p>
    <ul className="info-tooltip-list">
      <li>
        Be {MIN_PASSWORD_LENGTH}–{PASSWORD_MAX_LENGTH} characters
      </li>
      <li>Not be only numbers</li>
      <li>Not be common, like password123</li>
      <li>Not resemble your name or email</li>
    </ul>
  </>
)

type AccountType = 'customer' | 'seller'

interface AccountTypeConfig {
  role: Role
  title: string
  submitLabel: string
  // Sellers must give a phone number; customers can add one later from My Profile.
  askPhone: boolean
  readyNotice: string
  register: (values: RegisterValues, email: string) => Promise<User>
  switchPrompt: string
  switchLabel: string
  switchTo: string
}

const ACCOUNT_TYPES: Record<AccountType, AccountTypeConfig> = {
  customer: {
    role: 'CUSTOMER',
    title: 'Create your account',
    submitLabel: 'Create account',
    askPhone: false,
    readyNotice: 'Your account is ready. Sign in to start shopping.',
    register: (values, email) =>
      registerCustomer({
        email,
        password: values.password,
        first_name: values.first_name.trim(),
        last_name: values.last_name.trim(),
      }),
    switchPrompt: `Want to sell on ${APP_NAME}?`,
    switchLabel: 'Create a seller account',
    switchTo: '/register/seller',
  },
  seller: {
    role: 'SELLER',
    title: 'Create a seller account',
    submitLabel: 'Create seller account',
    askPhone: true,
    readyNotice: 'Your seller account is ready. Sign in to set up your shop.',
    register: (values, email) =>
      registerSeller({
        email,
        password: values.password,
        first_name: values.first_name.trim(),
        last_name: values.last_name.trim(),
        phone: values.phone.trim(),
      }),
    switchPrompt: 'Looking to shop instead?',
    switchLabel: 'Create a customer account',
    switchTo: '/register',
  },
}

interface RegisterLocationState {
  from?: { pathname: string; search?: string }
}

function validate(values: RegisterValues, askPhone: boolean): RegisterErrors {
  const errors: RegisterErrors = {}
  if (!values.first_name.trim()) {
    errors.first_name = 'Enter your first name.'
  }
  if (!values.email.trim()) {
    errors.email = 'Enter your email address.'
  } else if (!EMAIL_PATTERN.test(values.email.trim())) {
    errors.email = 'Enter a valid email address, like name@example.com.'
  }
  if (askPhone) {
    if (!values.phone.trim()) {
      errors.phone = 'Enter your phone number so customers and admins can reach you.'
    } else if (!PHONE_PATTERN.test(values.phone.trim())) {
      errors.phone = 'Enter 7 to 14 digits, with an optional leading +.'
    }
  }
  errors.password = passwordError(values.password)
  if (values.confirm_password !== values.password) {
    errors.confirm_password = "The passwords don't match."
  }
  return Object.fromEntries(Object.entries(errors).filter(([, message]) => message)) as RegisterErrors
}

export function RegisterPage({ accountType }: { accountType: AccountType }) {
  const config = ACCOUNT_TYPES[accountType]
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = (location.state as RegisterLocationState | null)?.from
  const [values, setValues] = useState<RegisterValues>(EMPTY_VALUES)
  const [errors, setErrors] = useState<RegisterErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)

  const updateField = (field: RegisterField, value: string) => {
    setValues((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: undefined }))
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const validationErrors = validate(values, config.askPhone)
    setErrors(validationErrors)
    setFormError(null)
    if (Object.keys(validationErrors).length > 0) {
      return
    }
    setSubmitting(true)
    const email = values.email.trim().toLowerCase()
    try {
      await config.register(values, email)
    } catch (error) {
      const fieldErrors = fieldErrorsOf(error)
      setErrors({
        first_name: fieldErrors.first_name?.[0],
        last_name: fieldErrors.last_name?.[0],
        email: fieldErrors.email?.[0],
        phone: fieldErrors.phone?.[0],
        password: fieldErrors.password?.join(' '),
      })
      setFormError(errorMessage(error))
      setSubmitting(false)
      return
    }
    try {
      await login(email, values.password, [config.role])
      if (accountType === 'seller') {
        navigate('/seller/shop', { replace: true })
      } else {
        const destination =
          from && canVisit(config.role, from.pathname) ? `${from.pathname}${from.search ?? ''}` : '/'
        navigate(destination, { replace: true })
      }
    } catch {
      navigate('/login', { replace: true, state: { notice: config.readyNotice, from } })
    }
  }

  const goToGoogleDestination = (signedInUser: User) => {
    const destination =
      from && canVisit(signedInUser.role, from.pathname)
        ? `${from.pathname}${from.search ?? ''}`
        : homePathFor(signedInUser.role)
    navigate(destination, { replace: true })
  }

  return (
    <div className="card register-card">
      <div className="card-header">
        <div>
          <h1 className="section-title">{config.title}</h1>
        </div>
      </div>
      <form onSubmit={handleSubmit} noValidate>
        <div className="register-name-row">
          <Input
            label="First name"
            labelAddon={<InfoTooltip label="How to enter your name">{NAME_TIP}</InfoTooltip>}
            value={values.first_name}
            onChange={(event) => updateField('first_name', event.target.value)}
            error={errors.first_name}
            autoComplete="given-name"
            maxLength={NAME_MAX_LENGTH}
            autoFocus
            required
          />
          <Input
            label="Last name (optional)"
            value={values.last_name}
            onChange={(event) => updateField('last_name', event.target.value)}
            error={errors.last_name}
            autoComplete="family-name"
            maxLength={NAME_MAX_LENGTH}
          />
        </div>
        <Input
          label="Email"
          type="email"
          value={values.email}
          onChange={(event) => updateField('email', event.target.value)}
          error={errors.email}
          autoComplete="email"
          inputMode="email"
          maxLength={254}
          required
        />
        {config.askPhone && (
          <Input
            label="Phone"
            type="tel"
            value={values.phone}
            onChange={(event) => updateField('phone', event.target.value)}
            error={errors.phone}
            placeholder="e.g. +919876543210"
            autoComplete="tel"
            inputMode="tel"
            maxLength={15}
            required
          />
        )}
        <div className="register-password-row">
          <div className="register-password">
            <Input
              label="Password"
              labelAddon={<InfoTooltip label="Password requirements">{PASSWORD_TIP}</InfoTooltip>}
              type={showPassword ? 'text' : 'password'}
              className="register-password-input"
              value={values.password}
              onChange={(event) => updateField('password', event.target.value)}
              error={errors.password}
              helperText={PASSWORD_HINT}
              autoComplete="new-password"
              maxLength={PASSWORD_MAX_LENGTH}
              required
            />
            <button
              type="button"
              className="register-password-toggle"
              onClick={() => setShowPassword((current) => !current)}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
              aria-pressed={showPassword}
            >
              <Icon name={showPassword ? 'eyeOff' : 'eye'} size={18} />
            </button>
          </div>
          <div className="register-password">
            <Input
              label="Confirm password"
              type={showConfirmPassword ? 'text' : 'password'}
              className="register-password-input"
              value={values.confirm_password}
              onChange={(event) => updateField('confirm_password', event.target.value)}
              error={errors.confirm_password}
              autoComplete="new-password"
              maxLength={PASSWORD_MAX_LENGTH}
              required
            />
            <button
              type="button"
              className="register-password-toggle"
              onClick={() => setShowConfirmPassword((current) => !current)}
              aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}
              aria-pressed={showConfirmPassword}
            >
              <Icon name={showConfirmPassword ? 'eyeOff' : 'eye'} size={18} />
            </button>
          </div>
        </div>
        {formError && (
          <div className="form-field">
            <Alert tone="error">{formError}</Alert>
          </div>
        )}
        <Button type="submit" loading={submitting} className="btn-block">
          {config.submitLabel}
        </Button>
      </form>
      {accountType === 'customer' && <GoogleAuthOption text="signup_with" onSignedIn={goToGoogleDestination} />}
      <p className="auth-footer">
        Already have an account?{' '}
        <Link to="/login" state={from ? { from } : undefined}>
          Sign in
        </Link>
      </p>
      <p className="auth-footer">
        {config.switchPrompt} <Link to={config.switchTo}>{config.switchLabel}</Link>
      </p>
    </div>
  )
}
