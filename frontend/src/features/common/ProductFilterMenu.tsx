import { CategoryFilterSelect } from '../../components/common/CategoryFilterSelect'
import { FilterMenu } from '../../components/common/FilterMenu'
import { Input, Select } from '../../components/ui/Input'
import type { Category } from '../../types'
import { PRODUCT_FILTER_KEYS, priceErrors } from './productFilters'
import { PRODUCT_STATUS_OPTIONS } from './productStatus'

interface ProductFilterValues {
  search?: string
  category?: number
  brand?: string
  status: string
  inStock?: boolean
  minPrice?: string
  maxPrice?: string
}

interface ProductFilterMenuProps<T extends Category> {
  values: ProductFilterValues
  categories: T[]
  categoryLabel?: (category: T) => string
}

export function ProductFilterMenu<T extends Category>({ values, categories, categoryLabel }: ProductFilterMenuProps<T>) {
  return (
    <FilterMenu label="Filter products" filterKeys={PRODUCT_FILTER_KEYS} validate={priceErrors}>
      {(errors) => (
        <>
          <Input
            label="Search"
            name="search"
            type="search"
            defaultValue={values.search ?? ''}
            placeholder="Name, description or exact SKU"
            maxLength={100}
          />
          <CategoryFilterSelect categories={categories} value={values.category} label={categoryLabel} />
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
            error={errors.min_price}
          />
          <Input
            label="Max price (₹)"
            name="max_price"
            inputMode="decimal"
            defaultValue={values.maxPrice ?? ''}
            placeholder="Any"
            error={errors.max_price}
          />
        </>
      )}
    </FilterMenu>
  )
}
