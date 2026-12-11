import type { ButtonVariant } from '../../../components/ui/Button'
import type { AccountAction } from '../../../services/adminUserService'
import type { AccountStatus, AdminUser, BadgeTone, Role, UserAdminAction } from '../../../types'

export const ROLES: Role[] = ['CUSTOMER', 'SELLER', 'ADMIN']

export const ROLE_LABELS: Record<Role, string> = { CUSTOMER: 'Customer', SELLER: 'Seller', ADMIN: 'Admin' }

export const ACCOUNT_STATUSES: AccountStatus[] = ['ACTIVE', 'SUSPENDED', 'DEACTIVATED', 'DELETED']

export const ACCOUNT_STATUS_LABELS: Record<AccountStatus, string> = {
  ACTIVE: 'Active',
  SUSPENDED: 'Suspended',
  DEACTIVATED: 'Deactivated',
  DELETED: 'Deleted',
}

export const ACCOUNT_STATUS_TONES: Record<AccountStatus, BadgeTone> = {
  ACTIVE: 'success',
  SUSPENDED: 'error',
  DEACTIVATED: 'neutral',
  DELETED: 'neutral',
}

export const ADMIN_ACTION_LABELS: Record<UserAdminAction['action'], string> = {
  SUSPEND: 'Suspended',
  DEACTIVATE: 'Deactivated',
  REACTIVATE: 'Reactivated',
}

const ACTIONS_BY_STATUS: Record<AccountStatus, AccountAction[]> = {
  ACTIVE: ['suspend', 'deactivate'],
  SUSPENDED: ['reactivate', 'deactivate'],
  DEACTIVATED: ['reactivate'],
  DELETED: [],
}

interface AccountActionConfig {
  label: string
  variant: ButtonVariant
  reasonLabel: string
  reasonOptional: boolean
  describe: (name: string) => string
}

export const ACCOUNT_ACTION_CONFIG: Record<AccountAction, AccountActionConfig> = {
  suspend: {
    label: 'Suspend user',
    variant: 'danger',
    reasonLabel: 'Reason for suspension',
    reasonOptional: false,
    describe: (name) =>
      `${name} will be signed out everywhere and can't sign in until you reactivate the account. If they run a shop, its products are hidden meanwhile.`,
  },
  deactivate: {
    label: 'Deactivate user',
    variant: 'danger',
    reasonLabel: 'Reason for deactivation',
    reasonOptional: false,
    describe: (name) =>
      `${name}'s account will be closed. Orders and other records are kept, and you can reactivate it later.`,
  },
  reactivate: {
    label: 'Reactivate user',
    variant: 'success',
    reasonLabel: 'Note (optional)',
    reasonOptional: true,
    describe: (name) => `${name} will be able to sign in again straight away.`,
  },
}

export function availableAccountActions(user: AdminUser, currentUserId: number | undefined): AccountAction[] {
  return user.is_protected || user.id === currentUserId ? [] : ACTIONS_BY_STATUS[user.account_status]
}
