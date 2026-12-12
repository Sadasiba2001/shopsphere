import { useEffect, useState } from 'react'

import { Alert } from '../../components/ui/Alert'
import { Badge } from '../../components/ui/Badge'
import { PasswordInput } from '../../components/ui/PasswordInput'
import { errorMessage, fieldErrorsOf } from '../../services/api'
import { connectGoogle, getGoogleConnection } from '../../services/authService'
import { googleClientId } from '../../services/googleIdentity'
import { GoogleSignInButton } from '../auth/components/GoogleSignInButton'

export function GoogleConnectionSection({ email }: { email: string }) {
  const enabled = Boolean(googleClientId())
  const [connected, setConnected] = useState<boolean | null>(null)
  const [password, setPassword] = useState('')
  const [passwordError, setPasswordError] = useState<string | undefined>()
  const [formError, setFormError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    if (!enabled) {
      return
    }
    let active = true
    getGoogleConnection()
      .then((connection) => {
        if (active) {
          setConnected(connection.connected)
        }
      })
      .catch(() => {
        if (active) {
          setConnected(null)
        }
      })
    return () => {
      active = false
    }
  }, [enabled])

  if (!enabled || connected === null) {
    return null
  }

  const handleCredential = async (idToken: string) => {
    setFormError(null)
    setNotice(null)
    if (!password) {
      setPasswordError('Enter your current password before choosing your Google account.')
      return
    }
    try {
      setNotice(await connectGoogle(idToken, password))
      setConnected(true)
      setPassword('')
    } catch (error) {
      setPasswordError(fieldErrorsOf(error).password?.[0])
      setFormError(errorMessage(error))
    }
  }

  return (
    <section className="card">
      <div className="card-header">
        <div>
          <h2 className="card-title">Google sign-in</h2>
          <p className="helper-text">Use the Google account for {email} to sign in without a password.</p>
        </div>
        {connected && <Badge tone="success">Connected</Badge>}
      </div>
      {!connected && (
        <div className="google-connect">
          <PasswordInput
            label="Current password"
            value={password}
            onChange={(event) => {
              setPassword(event.target.value)
              setPasswordError(undefined)
            }}
            error={passwordError}
            autoComplete="current-password"
          />
          <GoogleSignInButton text="continue_with" onCredential={handleCredential} />
        </div>
      )}
      {notice && (
        <div className="form-field">
          <Alert tone="success">{notice}</Alert>
        </div>
      )}
      {formError && (
        <div className="form-field">
          <Alert tone="error">{formError}</Alert>
        </div>
      )}
    </section>
  )
}
