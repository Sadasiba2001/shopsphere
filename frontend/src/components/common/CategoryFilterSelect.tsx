import type { Category } from '../../types'
import { Select } from '../ui/Input'
import { CategoryOptions } from './CategoryOptions'

interface CategoryFilterSelectProps<T extends Category> {
  categories: T[]
  value: number | undefined
  label?: (category: T) => string
}

export function CategoryFilterSelect<T extends Category>({ categories, value, label }: CategoryFilterSelectProps<T>) {
  return (
    <Select key={categories.length} label="Category" name="category" defaultValue={value ?? ''}>
      <option value="">All categories</option>
      <CategoryOptions categories={categories} label={label} />
    </Select>
  )
}
