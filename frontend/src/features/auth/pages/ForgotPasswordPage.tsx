import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'

import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import { errorMessage, fieldErrorsOf } from '../../../services/api'
import { requestPasswordReset } from '../../../services/authService'
import { EMAIL_PATTERN } from '../passwordRules'

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [emailError, setEmailError] = useState<string | undefined>()
  const [formError, setFormError] = useState<string | null>(null)
  const [sentMessage, setSentMessage] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const trimmed = email.trim()
    if (!trimmed) {
      setEmailError('Enter your email address.')
      return
    }
    if (!EMAIL_PATTERN.test(trimmed)) {
      setEmailError('Enter a valid email address, like name@example.com.')
      return
    }
    setEmailError(undefined)
    setFormError(null)
    setSubmitting(true)
    try {
      setSentMessage(await requestPasswordReset(trimmed))
    } catch (error) {
      setEmailError(fieldErrorsOf(error).email?.[0])
      setFormError(errorMessage(error))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="card">
      <div className="card-header">
        <div>
          <h1 className="section-title">Reset your password</h1>
        </div>
      </div>
      {sentMessage ? (
        <div className="stack stack-sm">
          <Alert tone="success" title="Check your email">
            {sentMessage} The link expires after a while, so use it soon.
          </Alert>
          <Button variant="secondary" onClick={() => setSentMessage(null)}>
            Send another link
          </Button>
        </div>
      ) : (
        <form onSubmit={handleSubmit} noValidate>
          <Input
            label="Email"
            type="email"
            value={email}
            onChange={(event) => {
              setEmail(event.target.value)
              setEmailError(undefined)
            }}
            error={emailError}
            autoComplete="email"
            autoFocus
            required
          />
          {formError && (
            <div className="form-field">
              <Alert tone="error">{formError}</Alert>
            </div>
          )}
          <Button type="submit" loading={submitting} className="btn-block">
            Send reset link
          </Button>
        </form>
      )}
      <p className="auth-footer">
        Remembered it? <Link to="/login">Back to sign in</Link>
      </p>
    </div>
  )
}
