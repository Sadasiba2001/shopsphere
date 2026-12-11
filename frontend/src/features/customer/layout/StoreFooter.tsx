import { Link } from 'react-router-dom'

import { APP_NAME } from '../../../config/brand'
import { Logo } from '../../../components/common/Logo'
import { mainCategories } from '../../../utils/categoryTree'
import { useStoreCategories } from '../catalog/storeCategoriesState'
import { ACCOUNT_LINKS } from './accountLinks'

const FOOTER_CATEGORY_LIMIT = 5

export function StoreFooter() {
  const { categories } = useStoreCategories()
  return (
    <footer className="store-footer">
      <div className="store-footer-inner">
        <div className="store-footer-brand">
          <Logo />
          <p>Products from independent shops, each reviewed and approved by {APP_NAME} before it can sell.</p>
        </div>
        <nav className="store-footer-column" aria-label="Shop">
          <h2 className="store-footer-title">Shop</h2>
          <Link to="/products">All products</Link>
          {mainCategories(categories).slice(0, FOOTER_CATEGORY_LIMIT).map((category) => (
            <Link key={category.id} to={`/categories/${category.slug}`}>
              {category.name}
            </Link>
          ))}
        </nav>
        <nav className="store-footer-column" aria-label="Your account">
          <h2 className="store-footer-title">Your account</h2>
          {ACCOUNT_LINKS.map((link) => (
            <Link key={link.to} to={link.to}>
              {link.label}
            </Link>
          ))}
          <Link to="/cart">Cart</Link>
        </nav>
        <nav className="store-footer-column" aria-label={`Sell on ${APP_NAME}`}>
          <h2 className="store-footer-title">Sell on {APP_NAME}</h2>
          <Link to="/register/seller">Create a seller account</Link>
          <Link to="/login">Seller sign in</Link>
        </nav>
      </div>
      <div className="store-footer-bottom">
        <p>© {new Date().getFullYear()} {APP_NAME}</p>
      </div>
    </footer>
  )
}
