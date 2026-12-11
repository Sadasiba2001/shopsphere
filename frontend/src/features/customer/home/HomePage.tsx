import { Link } from 'react-router-dom'

import { APP_NAME } from '../../../config/brand'
import { Icon } from '../../../components/common/Icon'
import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { mainCategories } from '../../../utils/categoryTree'
import { ProductSearchForm } from '../catalog/ProductSearchForm'
import { ProductShelf } from '../catalog/ProductShelf'
import { useStoreCategories } from '../catalog/storeCategoriesState'

const FEATURED_CATEGORY_LIMIT = 3

export function HomePage() {
  const { categories, categoriesLoading, categoriesError, reloadCategories } = useStoreCategories()
  const mains = mainCategories(categories)

  return (
    <div className="store-page">
      <section className="store-hero">
        <div className="store-hero-content">
          <h1 className="store-hero-title">Find something you'll love</h1>
          <p className="store-hero-text">
            Browse products from approved {APP_NAME} sellers, all in one place.
          </p>
          <ProductSearchForm size="large" />
          <div className="store-hero-actions">
            <Link to="/products" className="btn btn-primary">
              Shop all products
            </Link>
            <Link to="/products?ordering=newest" className="btn btn-secondary">
              See what's new
            </Link>
          </div>
        </div>
      </section>

      <section className="store-section" aria-labelledby="home-categories-title">
        <div className="store-section-header">
          <div>
            <h2 id="home-categories-title" className="section-title">
              Shop by category
            </h2>
          </div>
          <Link to="/products" className="store-section-link">
            All products
          </Link>
        </div>
        {categoriesLoading && <PageLoader label="Loading categories" />}
        {categoriesError && (
          <Alert
            tone="error"
            title="We couldn't load categories."
            action={
              <Button variant="secondary" onClick={reloadCategories}>
                Try again
              </Button>
            }
          >
            {categoriesError}
          </Alert>
        )}
        {!categoriesLoading && !categoriesError && mains.length === 0 && (
          <div className="card empty-state">
            <p>Categories will appear here once they're set up.</p>
          </div>
        )}
        {mains.length > 0 && (
          <ul className="category-grid">
            {mains.map((category) => (
              <li key={category.id}>
                <Link to={`/categories/${category.slug}`} className="category-tile">
                  <span className="icon-tile">
                    <Icon name="tag" />
                  </span>
                  <span>
                    <span className="category-tile-name">{category.name}</span>
                    {category.description && (
                      <span className="category-tile-description">{category.description}</span>
                    )}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>

      <ProductShelf
        title="New arrivals"
        viewAllTo="/products?ordering=newest"
        ordering="newest"
        limit={8}
      />

      {mains.slice(0, FEATURED_CATEGORY_LIMIT).map((category) => (
        <ProductShelf
          key={category.id}
          title={category.name}
          viewAllTo={`/categories/${category.slug}`}
          viewAllLabel={`Shop ${category.name}`}
          category={category.id}
          limit={4}
          hideWhenEmpty
        />
      ))}
    </div>
  )
}
