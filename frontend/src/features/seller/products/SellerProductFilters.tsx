import { useState, type MouseEvent } from 'react'

import { CategoryFilterSelect } from '../../../components/common/CategoryFilterSelect'
import { Dropdown } from '../../../components/common/Dropdown'
import { Icon } from '../../../components/common/Icon'
import { Button } from '../../../components/ui/Button'
import { Input, Select } from '../../../components/ui/Input'
import type { FilterChanges } from '../../../hooks/useFilterParams'
import type { Category, ProductOrdering } from '../../../types'
import { ORDERING_OPTIONS, priceErrors, type PriceErrors } from '../../common/productFilters'
import { PRODUCT_STATUS_OPTIONS } from '../../common/productStatus'

export interface SellerProductFilterValues {
  search?: string
  category?: number
  brand?: string
  status: string
  inStock?: boolean
  minPrice?: string
  maxPrice?: string
}

interface FilterPanelProps {
  values: SellerProductFilterValues
  categories: Category[]
  onApply: (changes: FilterChanges) => void
  onClear: () => void
}

function FilterPanel({ values, categories, onApply, onClear }: FilterPanelProps) {
  const [errors, setErrors] = useState<PriceErrors>(() => priceErrors(values.minPrice ?? '', values.maxPrice ?? ''))

  const apply = (event: MouseEvent<HTMLButtonElement>) => {
    event.preventDefault()
    const form = event.currentTarget.form
    if (!form) {
      return
    }
    const changes: Record<string, string> = {}
    new FormData(form).forEach((value, key) => {
      changes[key] = String(value).trim()
    })
    const nextErrors = priceErrors(changes.min_price, changes.max_price)
    setErrors(nextErrors)
    if (nextErrors.min || nextErrors.max) {
      event.stopPropagation()
      return
    }
    onApply(changes)
  }

  return (
    <form className="filter-popover is-wide" aria-label="Filter products" noValidate>
      <Input
        label="Search"
        name="search"
        type="search"
        defaultValue={values.search ?? ''}
        placeholder="Name, description or exact SKU"
        maxLength={100}
      />
      <div className="filter-popover-fields">
        <CategoryFilterSelect categories={categories} value={values.category} />
        <Input
          label="Brand"
          name="brand"
          defaultValue={values.brand ?? ''}
          maxLength={100}
          placeholder="Exact brand name"
        />
        <Select label="Status" name="is_active" defaultValue={values.status}>
          <option value="">Active and inactive</option>
          {PRODUCT_STATUS_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </Select>
        <Select label="Stock" name="in_stock" defaultValue={values.inStock === undefined ? '' : String(values.inStock)}>
          <option value="">Any stock</option>
          <option value="true">In stock</option>
          <option value="false">Out of stock</option>
        </Select>
        <Input
          label="Min price (₹)"
          name="min_price"
          inputMode="decimal"
          defaultValue={values.minPrice ?? ''}
          placeholder="0"
          error={errors.min}
        />
        <Input
          label="Max price (₹)"
          name="max_price"
          inputMode="decimal"
          defaultValue={values.maxPrice ?? ''}
          placeholder="Any"
          error={errors.max}
        />
      </div>
      <div className="filter-popover-actions">
        <Button variant="secondary" onClick={onClear}>
          Clear filters
        </Button>
        <Button type="submit" onClick={apply}>
          Apply filters
        </Button>
      </div>
    </form>
  )
}

interface SellerProductFiltersProps extends FilterPanelProps {
  resetKey: string
  activeCount: number
}

export function SellerProductFilters({ resetKey, activeCount, ...panel }: SellerProductFiltersProps) {
  return (
    <Dropdown
      iconOnly
      accessibleLabel={activeCount > 0 ? `Filter products, ${activeCount} applied` : 'Filter products'}
      label={
        <>
          <Icon name="filter" size={18} />
          {activeCount > 0 && <span className="dropdown-icon-count">{activeCount}</span>}
        </>
      }
    >
      <FilterPanel key={resetKey} {...panel} />
    </Dropdown>
  )
}

interface SellerProductSortProps {
  value: ProductOrdering
  onChange: (value: ProductOrdering) => void
}

export function SellerProductSort({ value, onChange }: SellerProductSortProps) {
  const current = ORDERING_OPTIONS.find((option) => option.value === value)
  return (
    <Dropdown iconOnly accessibleLabel={`Sort products: ${current?.label}`} label={<Icon name="sort" size={18} />}>
      {ORDERING_OPTIONS.map((option) => (
        <button
          key={option.value}
          type="button"
          className="dropdown-item"
          aria-pressed={option.value === value}
          onClick={() => onChange(option.value)}
        >
          {option.label}
          {option.value === value && <Icon name="check" size={16} />}
        </button>
      ))}
    </Dropdown>
  )
}
