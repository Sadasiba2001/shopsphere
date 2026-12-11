import { NavLink, Outlet } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import { ACCOUNT_LINKS } from '../layout/accountLinks'

export function AccountLayout() {
  return (
    <div className="store-page account-layout">
      <nav className="account-nav" aria-label="Your account">
        {ACCOUNT_LINKS.map((link) => (
          <NavLink
            key={link.to}
            to={link.to}
            className={({ isActive }) => (isActive ? 'account-nav-link is-active' : 'account-nav-link')}
          >
            <Icon name={link.icon} size={18} />
            {link.label}
          </NavLink>
        ))}
      </nav>
      <div className="account-content">
        <Outlet />
      </div>
    </div>
  )
}
