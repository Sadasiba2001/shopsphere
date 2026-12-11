const DELETED_ACCOUNT_DOMAIN = '@deleted.invalid'

export function EmailLink({ email }: { email: string }) {
  return email.endsWith(DELETED_ACCOUNT_DOMAIN) ? <>Removed</> : <a href={`mailto:${email}`}>{email}</a>
}
