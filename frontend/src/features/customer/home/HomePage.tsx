import { Link } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import { PageLoader } from '../../../components/common/PageLoader'
import { useAsync } from '../../../hooks/useAsync'
import { getHomeCatalog } from '../../../services/catalogService'
import { ProductShelfView } from '../catalog/ProductShelf'

const NEW_ARRIVALS_PRIORITY_COUNT = 4

export function HomePage() {
  const { data, error, loading, reload } = useAsync(getHomeCatalog)
  const mains = data?.categories ?? []

  return (
    <div className="store-page">
      <ProductShelfView
        title="New arrivals"
        viewAllTo="/products?ordering=newest"
        products={data?.new_arrivals ?? null}
        loading={loading}
        error={error}
        reload={reload}
        priorityCount={NEW_ARRIVALS_PRIORITY_COUNT}
      />

      {data?.category_shelves.map(({ category, products }) => (
        <ProductShelfView
          key={category.id}
          title={category.name}
          viewAllTo={`/categories/${category.slug}`}
          viewAllLabel={`Shop ${category.name}`}
          products={products}
          loading={false}
          error={null}
          reload={reload}
          hideWhenEmpty
        />
      ))}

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
        {loading && <PageLoader label="Loading categories" />}
        {data && mains.length === 0 && (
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
    </div>
  )
}
