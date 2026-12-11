export const MIN_PASSWORD_LENGTH = 8
export const PASSWORD_MAX_LENGTH = 128
export const PASSWORD_HELP = `At least ${MIN_PASSWORD_LENGTH} characters. Avoid common, all-number, or name-like passwords.`
export const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
export const PHONE_PATTERN = /^\+?[0-9]{7,14}$/

export function passwordError(password: string): string | undefined {
  if (!password) {
    return 'Enter a password.'
  }
  if (password.length < MIN_PASSWORD_LENGTH) {
    return `Use at least ${MIN_PASSWORD_LENGTH} characters.`
  }
  if (/^\d+$/.test(password)) {
    return 'Use letters or symbols too, not only numbers.'
  }
  return undefined
}
