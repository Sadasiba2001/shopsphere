import { useState, type FormEvent, type MouseEvent } from 'react'

import { Dropdown } from '../../../components/common/Dropdown'
import { Icon } from '../../../components/common/Icon'
import { Button } from '../../../components/ui/Button'
import { Input } from '../../../components/ui/Input'
import type { FilterChanges } from '../../../hooks/useFilterParams'
import type { AdminCategory, ProductOrdering } from '../../../types'
import { adminCategoryLabel } from '../../../utils/categoryTree'
import { formatCurrency } from '../../../utils/formatCurrency'
import { ORDERING_OPTIONS, priceErrors, type PriceErrors } from '../../common/productFilters'
import { PRODUCT_STATUS_OPTIONS } from '../../common/productStatus'
import type { ViewMode } from './productListOptions'

interface PillOption {
  value: string
  label: string
}

interface FilterSelectProps {
  label: string
  value: string
  options: PillOption[]
  active: boolean
  onChange: (value: string) => void
}

/** A pill that reads "Label: Value". The native select sits on top (invisible) so it stays fully accessible. */
function FilterSelect({ label, value, options, active, onChange }: FilterSelectProps) {
  const current = options.find((option) => option.value === value) ?? options[0]
  return (
    <label className={['filter-pill', active ? 'is-active' : ''].filter(Boolean).join(' ')}>
      <span className="filter-pill-text" aria-hidden="true">
        {label}: <strong>{current?.label}</strong>
      </span>
      <Icon name="chevronDown" size={16} />
      <select
        className="filter-pill-select"
        aria-label={label}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  )
}

function formValue(form: HTMLFormElement | null, name: string): string {
  const value = form ? new FormData(form).get(name) : null
  return typeof value === 'string' ? value.trim() : ''
}

interface PriceRangeFormProps {
  minPrice: string
  maxPrice: string
  onApply: (changes: FilterChanges) => void
}

function PriceRangeForm({ minPrice, maxPrice, onApply }: PriceRangeFormProps) {
  const [errors, setErrors] = useState<PriceErrors>(() => priceErrors(minPrice, maxPrice))

  const apply = (event: MouseEvent<HTMLButtonElement>) => {
    event.preventDefault()
    const min = formValue(event.currentTarget.form, 'min_price')
    const max = formValue(event.currentTarget.form, 'max_price')
    const nextErrors = priceErrors(min, max)
    if (nextErrors.min || nextErrors.max) {
      // Keep the pop-up open so the errors can be fixed.
      event.stopPropagation()
      setErrors(nextErrors)
      return
    }
    onApply({ min_price: min, max_price: max })
  }

  return (
    <form className="filter-popover" noValidate onSubmit={(event: FormEvent) => event.preventDefault()}>
      <div className="filter-popover-fields">
        <Input
          label="Min price (₹)"
          name="min_price"
          inputMode="decimal"
          defaultValue={minPrice}
          placeholder="0"
          error={errors.min}
        />
        <Input
          label="Max price (₹)"
          name="max_price"
          inputMode="decimal"
          defaultValue={maxPrice}
          placeholder="Any"
          error={errors.max}
        />
      </div>
      <div className="filter-popover-actions">
        <Button type="submit" onClick={apply}>
          Apply
        </Button>
        <Button variant="secondary" onClick={() => onApply({ min_price: null, max_price: null })}>
          Reset
        </Button>
      </div>
    </form>
  )
}

interface MoreFiltersFormProps {
  brand: string
  onApply: (changes: FilterChanges) => void
}

function MoreFiltersForm({ brand, onApply }: MoreFiltersFormProps) {
  return (
    <form className="filter-popover" noValidate onSubmit={(event: FormEvent) => event.preventDefault()}>
      <Input label="Brand" name="brand" defaultValue={brand} maxLength={100} placeholder="Exact brand name" />
      <div className="filter-popover-actions">
        <Button
          type="submit"
          onClick={(event) => {
            event.preventDefault()
            onApply({ brand: formValue(event.currentTarget.form, 'brand') })
          }}
        >
          Apply
        </Button>
        <Button variant="secondary" onClick={() => onApply({ brand: null })}>
          Reset
        </Button>
      </div>
    </form>
  )
}

function priceLabel(min: string | undefined, max: string | undefined): string {
  const format = (value: string) => formatCurrency(value).replace(/\.00$/, '')
  if (min && max) {
    return `${format(min)} – ${format(max)}`
  }
  if (min) {
    return `From ${format(min)}`
  }
  if (max) {
    return `Up to ${format(max)}`
  }
  return 'Price range'
}

export interface ProductFilterValues {
  search?: string
  category?: number
  brand?: string
  status: string
  inStock?: boolean
  minPrice?: string
  maxPrice?: string
  validMinPrice?: string
  validMaxPrice?: string
  ordering?: ProductOrdering
}

interface ProductFilterBarProps {
  values: ProductFilterValues
  categories: AdminCategory[]
  hasFilters: boolean
  view: ViewMode
  onViewChange: (view: ViewMode) => void
  onChange: (changes: FilterChanges) => void
  onClear: () => void
}

const booleanValue = (value: boolean | undefined) => (value === undefined ? '' : String(value))

export function ProductFilterBar({
  values,
  categories,
  hasFilters,
  view,
  onViewChange,
  onChange,
  onClear,
}: ProductFilterBarProps) {
  const priceSet = values.minPrice !== undefined || values.maxPrice !== undefined

  return (
    <div className="product-toolbar">
      <div className="product-toolbar-top">
        <form
          key={values.search ?? ''}
          className="product-search-bar"
          role="search"
          aria-label="Search products"
          onSubmit={(event) => {
            event.preventDefault()
            onChange({ search: formValue(event.currentTarget, 'search') })
          }}
        >
          <Icon name="search" size={18} />
          <input
            className="input"
            type="search"
            name="search"
            aria-label="Search products"
            defaultValue={values.search ?? ''}
            placeholder="Search by name, brand, description or exact SKU…"
            maxLength={100}
            onChange={(event) => {
              // The browser's clear (×) button empties the box: drop the search right away.
              if (event.target.value === '' && values.search) {
                onChange({ search: null })
              }
            }}
          />
        </form>
        <div className="view-toggle" role="group" aria-label="Choose how products are shown">
          <button
            type="button"
            aria-pressed={view === 'list'}
            aria-label="List view"
            title="List view"
            onClick={() => onViewChange('list')}
          >
            <Icon name="list" size={18} />
          </button>
          <button
            type="button"
            aria-pressed={view === 'grid'}
            aria-label="Grid view"
            title="Grid view"
            onClick={() => onViewChange('grid')}
          >
            <Icon name="grid" size={18} />
          </button>
        </div>
      </div>

      <div className="product-toolbar-filters" aria-label="Filters" role="group">
        <FilterSelect
          label="Category"
          value={values.category === undefined ? '' : String(values.category)}
          active={values.category !== undefined}
          options={[
            { value: '', label: 'All' },
            ...categories.map((category) => ({
              value: String(category.id),
              label: adminCategoryLabel(category),
            })),
          ]}
          onChange={(value) => onChange({ category: value })}
        />
        <FilterSelect
          label="Status"
          value={values.status}
          active={values.status !== ''}
          options={[
            { value: '', label: 'Any' },
            ...PRODUCT_STATUS_OPTIONS,
          ]}
          onChange={(value) => onChange({ is_active: value })}
        />
        <FilterSelect
          label="Stock"
          value={booleanValue(values.inStock)}
          active={values.inStock !== undefined}
          options={[
            { value: '', label: 'Any' },
            { value: 'true', label: 'In stock' },
            { value: 'false', label: 'Out of stock' },
          ]}
          onChange={(value) => onChange({ in_stock: value })}
        />
        <Dropdown
          label={priceLabel(values.validMinPrice, values.validMaxPrice)}
          accessibleLabel="Price range"
          buttonClassName={['filter-pill', priceSet ? 'is-active' : ''].filter(Boolean).join(' ')}
          align="start"
        >
          <PriceRangeForm
            key={`${values.minPrice ?? ''}|${values.maxPrice ?? ''}`}
            minPrice={values.minPrice ?? ''}
            maxPrice={values.maxPrice ?? ''}
            onApply={onChange}
          />
        </Dropdown>
        <FilterSelect
          label="Sort by"
          value={values.ordering ?? 'newest'}
          active={false}
          options={ORDERING_OPTIONS}
          onChange={(value) => onChange({ ordering: value === 'newest' ? null : value })}
        />
        <Dropdown
          label={
            <>
              <Icon name="sliders" size={16} />
              More filters
              {values.brand && <span className="filter-pill-count">1</span>}
            </>
          }
          accessibleLabel={values.brand ? 'More filters, 1 applied' : 'More filters'}
          buttonClassName={['filter-pill', values.brand ? 'is-active' : ''].filter(Boolean).join(' ')}
          align="start"
        >
          <MoreFiltersForm key={values.brand ?? ''} brand={values.brand ?? ''} onApply={onChange} />
        </Dropdown>
        {hasFilters && (
          <button type="button" className="filter-clear" onClick={onClear}>
            Clear
          </button>
        )}
      </div>
    </div>
  )
}
