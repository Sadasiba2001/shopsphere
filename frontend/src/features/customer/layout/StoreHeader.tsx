import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'

import { APP_NAME } from '../../../config/brand'
import { Dropdown } from '../../../components/common/Dropdown'
import { Icon } from '../../../components/common/Icon'
import { Logo } from '../../../components/common/Logo'
import { useAuth } from '../../../hooks/useAuth'
import { mainCategories } from '../../../utils/categoryTree'
import { homePathFor } from '../../../utils/homePath'
import { useCart } from '../cart/cartState'
import { ProductSearchForm } from '../catalog/ProductSearchForm'
import { useStoreCategories } from '../catalog/storeCategoriesState'
import { ACCOUNT_LINKS } from './accountLinks'

const MOBILE_NAV_ID = 'store-mobile-nav'

function navClass({ isActive }: { isActive: boolean }) {
  return isActive ? 'store-nav-link is-active' : 'store-nav-link'
}

export function StoreHeader() {
  const { user, status, logout } = useAuth()
  const categories = mainCategories(useStoreCategories().categories)
  const { enabled: cartEnabled, itemCount } = useCart()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)

  const signedIn = status === 'authenticated' && user !== null
  const isCustomer = signedIn && user.role === 'CUSTOMER'
  const showCart = status !== 'loading' && (!signedIn || cartEnabled)
  const showAssistant = status !== 'loading' && (!signedIn || isCustomer)
  const cartLabel = itemCount === 1 ? 'Cart, 1 item' : `Cart, ${itemCount} items`

  const signOut = () => {
    setMenuOpen(false)
    logout()
    navigate('/', { replace: true })
  }

  return (
    <header className="store-header">
      <div className="store-header-inner">
        <button
          type="button"
          className="btn btn-secondary btn-icon store-menu-toggle"
          aria-expanded={menuOpen}
          aria-controls={MOBILE_NAV_ID}
          aria-label={menuOpen ? 'Close menu' : 'Open menu'}
          onClick={() => setMenuOpen((current) => !current)}
        >
          <Icon name={menuOpen ? 'close' : 'menu'} />
        </button>

        <Link to="/" className="store-logo-link" aria-label={`${APP_NAME} home`}>
          <Logo />
        </Link>

        <nav className="store-nav" aria-label="Main">
          <NavLink to="/" end className={navClass}>
            Home
          </NavLink>
          <NavLink to="/products" className={navClass}>
            Products
          </NavLink>
          <Dropdown label="Categories" buttonClassName="store-nav-link" align="start">
            <Link to="/products" className="dropdown-item">
              All products
            </Link>
            {categories.map((category) => (
              <Link key={category.id} to={`/categories/${category.slug}`} className="dropdown-item">
                {category.name}
              </Link>
            ))}
          </Dropdown>
          {showAssistant && (
            <NavLink to="/assistant" className={navClass}>
              Ask AI
            </NavLink>
          )}
        </nav>

        <ProductSearchForm className="store-search-desktop" />

        <div className="store-actions">
          {showCart && (
            <Link to="/cart" className="store-cart" aria-label={cartLabel}>
              <Icon name="cart" />
              {itemCount > 0 && (
                <span className="store-cart-count" aria-hidden="true">
                  {itemCount > 99 ? '99+' : itemCount}
                </span>
              )}
              <span className="store-action-label">Cart</span>
            </Link>
          )}

          {status === 'unauthenticated' && (
            <>
              <Link to="/login" className="btn btn-secondary store-auth-link">
                Sign in
              </Link>
              <Link to="/register" className="btn btn-primary store-auth-link store-register-link">
                Register
              </Link>
            </>
          )}

          {signedIn && (
            <Dropdown
              label={
                <>
                  <Icon name="user" size={18} />
                  <span className="store-action-label">{isCustomer ? user.first_name || 'My account' : 'Account'}</span>
                </>
              }
              accessibleLabel="My account"
              buttonClassName="store-account-toggle"
            >
              <p className="dropdown-heading">
                Signed in as
                <span className="dropdown-heading-email">{user.email}</span>
              </p>
              {isCustomer ? (
                ACCOUNT_LINKS.map((link) => (
                  <Link key={link.to} to={link.to} className="dropdown-item">
                    <Icon name={link.icon} size={18} />
                    {link.label}
                  </Link>
                ))
              ) : (
                <Link to={homePathFor(user.role)} className="dropdown-item">
                  <Icon name="dashboard" size={18} />
                  Go to your dashboard
                </Link>
              )}
              <button type="button" className="dropdown-item" onClick={signOut}>
                <Icon name="logout" size={18} />
                Sign out
              </button>
            </Dropdown>
          )}
        </div>
      </div>

      <div className="store-search-row">
        <ProductSearchForm />
      </div>

      <nav
        id={MOBILE_NAV_ID}
        className="store-mobile-nav"
        aria-label="Menu"
        hidden={!menuOpen}
        onClick={(event) => {
          if ((event.target as HTMLElement).closest('a')) {
            setMenuOpen(false)
          }
        }}
      >
        <NavLink to="/" end className={navClass}>
          Home
        </NavLink>
        <NavLink to="/products" end className={navClass}>
          Products
        </NavLink>
        {showAssistant && (
          <NavLink to="/assistant" className={navClass}>
            Ask AI
          </NavLink>
        )}
        {categories.length > 0 && (
          <div className="store-mobile-group">
            <p className="nav-group-label">Categories</p>
            {categories.map((category) => (
              <Link key={category.id} to={`/categories/${category.slug}`} className="store-nav-link">
                {category.name}
              </Link>
            ))}
          </div>
        )}
        <div className="store-mobile-group">
          <p className="nav-group-label">Account</p>
          {status === 'unauthenticated' && (
            <>
              <Link to="/login" className="store-nav-link">
                Sign in
              </Link>
              <Link to="/register" className="store-nav-link">
                Create an account
              </Link>
            </>
          )}
          {isCustomer &&
            ACCOUNT_LINKS.map((link) => (
              <NavLink key={link.to} to={link.to} className={navClass}>
                {link.label}
              </NavLink>
            ))}
          {signedIn && !isCustomer && (
            <Link to={homePathFor(user.role)} className="store-nav-link">
              Go to your dashboard
            </Link>
          )}
          {signedIn && (
            <button type="button" className="store-nav-link" onClick={signOut}>
              Sign out
            </button>
          )}
        </div>
      </nav>
    </header>
  )
}
