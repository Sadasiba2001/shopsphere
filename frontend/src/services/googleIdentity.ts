const GOOGLE_SCRIPT_URL = 'https://accounts.google.com/gsi/client'
const LOAD_ERROR_MESSAGE = "Google sign-in couldn't be loaded."

export type GoogleButtonText = 'signin_with' | 'signup_with' | 'continue_with'

export interface GoogleCredentialResponse {
  credential: string
}

interface GoogleButtonOptions {
  theme: 'outline'
  size: 'large'
  shape: 'rectangular'
  text: GoogleButtonText
  width: number
}

export interface GoogleIdentityApi {
  initialize(options: { client_id: string; callback: (response: GoogleCredentialResponse) => void }): void
  renderButton(parent: HTMLElement, options: GoogleButtonOptions): void
}

declare global {
  interface Window {
    google?: { accounts?: { id?: GoogleIdentityApi } }
  }
}

let loading: Promise<GoogleIdentityApi> | null = null

export function googleClientId(): string {
  return import.meta.env.VITE_GOOGLE_CLIENT_ID ?? ''
}

function loadedApi(): GoogleIdentityApi | undefined {
  return window.google?.accounts?.id
}

export function loadGoogleIdentity(): Promise<GoogleIdentityApi> {
  const api = loadedApi()
  if (api) {
    return Promise.resolve(api)
  }
  loading ??= new Promise<GoogleIdentityApi>((resolve, reject) => {
    const script = document.createElement('script')
    script.src = GOOGLE_SCRIPT_URL
    script.async = true
    script.onload = () => {
      const loaded = loadedApi()
      if (loaded) {
        resolve(loaded)
      } else {
        loading = null
        reject(new Error(LOAD_ERROR_MESSAGE))
      }
    }
    script.onerror = () => {
      loading = null
      script.remove()
      reject(new Error(LOAD_ERROR_MESSAGE))
    }
    document.head.appendChild(script)
  })
  return loading
}
