import type { Role } from '../types'

const HOME_PATHS: Record<Role, string> = {
  ADMIN: '/admin/dashboard',
  SELLER: '/seller/dashboard',
  CUSTOMER: '/',
}

const AREA_PREFIXES: Partial<Record<Role, string>> = {
  ADMIN: '/admin',
  SELLER: '/seller',
}

const PANEL_PREFIXES = Object.values(AREA_PREFIXES)

export const PANEL_ROLES: Role[] = ['ADMIN', 'SELLER']

function isUnder(pathname: string, prefix: string): boolean {
  return pathname === prefix || pathname.startsWith(`${prefix}/`)
}

export function homePathFor(role: Role): string {
  return HOME_PATHS[role]
}

export function canVisit(role: Role, pathname: string): boolean {
  const prefix = AREA_PREFIXES[role]
  if (prefix) {
    return isUnder(pathname, prefix)
  }
  return !PANEL_PREFIXES.some((panelPrefix) => panelPrefix && isUnder(pathname, panelPrefix))
}
