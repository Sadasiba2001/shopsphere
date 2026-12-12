import { useState } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { useAuth } from '../../../hooks/useAuth'
import { errorMessage } from '../../../services/api'
import { googleClientId, type GoogleButtonText } from '../../../services/googleIdentity'
import type { User } from '../../../types'
import { GoogleSignInButton } from './GoogleSignInButton'

interface GoogleAuthOptionProps {
  text: GoogleButtonText
  onSignedIn?: (user: User) => void
}

export function GoogleAuthOption({ text, onSignedIn }: GoogleAuthOptionProps) {
  const { loginWithGoogle } = useAuth()
  const [error, setError] = useState<string | null>(null)
  const [signingIn, setSigningIn] = useState(false)

  if (!googleClientId()) {
    return null
  }

  const handleCredential = async (idToken: string) => {
    setError(null)
    setSigningIn(true)
    try {
      const user = await loginWithGoogle(idToken)
      onSignedIn?.(user)
    } catch (signInError) {
      setError(errorMessage(signInError))
      setSigningIn(false)
    }
  }

  return (
    <div className="google-auth-option">
      <p className="auth-divider">
        <span>or</span>
      </p>
      <GoogleSignInButton text={text} onCredential={handleCredential} />
      {signingIn && <p className="helper-text">Signing you in with Google…</p>}
      {error && (
        <div className="form-field">
          <Alert tone="error">{error}</Alert>
        </div>
      )}
    </div>
  )
}
