import { useEffect, useRef, useState } from 'react'

import { Alert } from '../../../components/ui/Alert'
import { googleClientId, loadGoogleIdentity, type GoogleButtonText } from '../../../services/googleIdentity'

const DEFAULT_BUTTON_WIDTH = 320
const MAX_BUTTON_WIDTH = 400

interface GoogleSignInButtonProps {
  text: GoogleButtonText
  onCredential: (idToken: string) => void
}

export function GoogleSignInButton({ text, onCredential }: GoogleSignInButtonProps) {
  const container = useRef<HTMLDivElement>(null)
  const credentialHandler = useRef(onCredential)
  const [failed, setFailed] = useState(false)
  const [ready, setReady] = useState(false)
  const clientId = googleClientId()

  useEffect(() => {
    credentialHandler.current = onCredential
  }, [onCredential])

  useEffect(() => {
    if (!clientId) {
      return
    }
    let active = true
    loadGoogleIdentity()
      .then((google) => {
        const parent = container.current
        if (!active || !parent) {
          return
        }
        google.initialize({
          client_id: clientId,
          callback: (response) => credentialHandler.current(response.credential),
        })
        google.renderButton(parent, {
          theme: 'outline',
          size: 'large',
          shape: 'rectangular',
          text,
          width: Math.min(parent.offsetWidth || DEFAULT_BUTTON_WIDTH, MAX_BUTTON_WIDTH),
        })
        setReady(true)
      })
      .catch(() => {
        if (active) {
          setFailed(true)
        }
      })
    return () => {
      active = false
    }
  }, [clientId, text])

  if (!clientId) {
    return null
  }

  if (failed) {
    return <Alert tone="warning">Google sign-in couldn't be loaded. Try again later or use your email and password.</Alert>
  }

  return (
    <div className="google-sign-in">
      {!ready && <p className="helper-text google-sign-in-loading">Loading Google sign-in…</p>}
      <div ref={container} className="google-sign-in-button" data-testid="google-sign-in" />
    </div>
  )
}
