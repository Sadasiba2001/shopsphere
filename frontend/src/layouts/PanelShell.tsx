import { useState, type ReactNode } from 'react'
import { Link, useLocation } from 'react-router-dom'

import { Icon, type IconName } from '../components/common/Icon'
import { Logo } from '../components/common/Logo'
import { UserAvatar } from '../components/common/UserAvatar'
import { Button } from '../components/ui/Button'
import { useAuth } from '../hooks/useAuth'
import { formatName } from '../utils/formatName'

export interface NavItem {
  label: string
  icon: IconName
  to?: string
  isActive?: (pathname: string) => boolean
  unavailable?: string
}

export interface NavSection {
  items: NavItem[]
}

function SidebarLink({ item, pathname, onNavigate }: { item: NavItem; pathname: string; onNavigate: () => void }) {
  if (!item.to || item.unavailable) {
    return (
      <span className="nav-link is-disabled" aria-disabled="true" title={`${item.label}: ${item.unavailable}`}>
        <Icon name={item.icon} />
        <span className="nav-label">{item.label}</span>
        <span className="nav-tag">Soon</span>
      </span>
    )
  }
  const active = item.isActive ? item.isActive(pathname) : pathname === item.to
  return (
    <Link
      to={item.to}
      className={`nav-link${active ? ' is-active' : ''}`}
      aria-current={active ? 'page' : undefined}
      title={item.label}
      onClick={onNavigate}
    >
      <Icon name={item.icon} />
      <span className="nav-label">{item.label}</span>
    </Link>
  )
}

interface PanelShellProps {
  navSections: NavSection[]
  panelTitle: string
  roleLabel: string
  settingsPath: string
  children: ReactNode
}

export function PanelShell({ navSections, panelTitle, roleLabel, settingsPath, children }: PanelShellProps) {
  const { user, logout } = useAuth()
  const { pathname } = useLocation()
  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)

  const sidebarClasses = ['app-sidebar', collapsed ? 'is-collapsed' : '', mobileOpen ? 'is-open' : '']
    .filter(Boolean)
    .join(' ')

  return (
    <div className="app-shell">
      {mobileOpen && <div className="sidebar-backdrop" onClick={() => setMobileOpen(false)} aria-hidden="true" />}

      <aside id="panel-sidebar" className={sidebarClasses} aria-label={`${panelTitle} navigation`}>
        <div className="sidebar-brand">
          <Logo />
          <Button
            variant="secondary"
            iconOnly
            className="hide-with-sidebar"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
          >
            <Icon name="close" size={18} />
          </Button>
        </div>
        <nav className="sidebar-nav">
          {navSections.map((section, index) => (
            <div key={index} className="nav-section">
              {section.items.map((item) => (
                <SidebarLink
                  key={item.label}
                  item={item}
                  pathname={pathname}
                  onNavigate={() => setMobileOpen(false)}
                />
              ))}
            </div>
          ))}
        </nav>
      </aside>

      <div className="app-body">
        <header className="app-header">
          <Button
            variant="secondary"
            iconOnly
            className="hide-with-sidebar"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation"
            aria-controls="panel-sidebar"
            aria-expanded={mobileOpen}
          >
            <Icon name="menu" />
          </Button>
          <Button
            variant="secondary"
            iconOnly
            className="hide-without-sidebar"
            onClick={() => setCollapsed((current) => !current)}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-controls="panel-sidebar"
            aria-expanded={!collapsed}
          >
            <Icon name="sidebar" />
          </Button>
          <span className="header-title hide-mobile">{panelTitle}</span>
          {user && (
            <>
              <div className="header-actions">
                <Link
                  to={settingsPath}
                  className="btn btn-secondary btn-icon"
                  aria-label="Settings"
                  aria-current={pathname === settingsPath ? 'page' : undefined}
                  title="Settings"
                >
                  <Icon name="settings" size={18} />
                </Link>
                <Button variant="secondary" iconOnly onClick={logout} aria-label="Sign out" title="Sign out">
                  <Icon name="logout" size={18} />
                </Button>
              </div>
              <div className="header-user">
                <div className="header-user-info hide-mobile">
                  <div className="header-user-name" title={formatName(user)}>
                    {formatName(user)}
                  </div>
                  <div className="header-user-role">{roleLabel}</div>
                </div>
                <UserAvatar user={user} />
              </div>
            </>
          )}
        </header>
        <main className="app-main">
          <div className="app-content">{children}</div>
        </main>
      </div>
    </div>
  )
}
