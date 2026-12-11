import { formatInitials, formatName } from '../../utils/formatName'

interface UserAvatarProps {
  user: { first_name: string; last_name: string; email: string }
}

export function UserAvatar({ user }: UserAvatarProps) {
  return (
    <span className="avatar" role="img" aria-label={formatName(user)} title={formatName(user)}>
      <span aria-hidden="true">{formatInitials(user)}</span>
    </span>
  )
}
