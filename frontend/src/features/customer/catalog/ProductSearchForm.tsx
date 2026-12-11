import { useId, type FormEvent } from 'react'
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'

interface ProductSearchFormProps {
  className?: string
  size?: 'default' | 'large'
}

export function ProductSearchForm({ className, size = 'default' }: ProductSearchFormProps) {
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const inputId = useId()
  const currentSearch = location.pathname === '/products' ? (searchParams.get('search') ?? '') : ''

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const query = String(new FormData(event.currentTarget).get('search') ?? '').trim()
    navigate(query ? `/products?search=${encodeURIComponent(query)}` : '/products')
  }

  return (
    <form
      key={currentSearch}
      role="search"
      className={['product-search', size === 'large' ? 'product-search-large' : '', className ?? '']
        .filter(Boolean)
        .join(' ')}
      onSubmit={handleSubmit}
    >
      <label htmlFor={inputId} className="sr-only">
        Search products
      </label>
      <span className="product-search-icon" aria-hidden="true">
        <Icon name="search" size={18} />
      </span>
      <input
        id={inputId}
        name="search"
        type="search"
        className="input"
        placeholder="Search products, brands and more"
        defaultValue={currentSearch}
        maxLength={100}
        autoComplete="off"
      />
      <button type="submit" className="btn btn-primary">
        Search
      </button>
    </form>
  )
}
