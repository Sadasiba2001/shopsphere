import type { Category } from '../../types'
import { categoryPathLabel, groupByMainCategory } from '../../utils/categoryTree'

interface CategoryOptionsProps<T extends Category> {
  categories: T[]
  label?: (category: T) => string
  isDisabled?: (category: T) => boolean
}

export function CategoryOptions<T extends Category>({
  categories,
  label = categoryPathLabel,
  isDisabled,
}: CategoryOptionsProps<T>) {
  return groupByMainCategory(categories).map((group) => {
    const options = group.map((category) => (
      <option key={category.id} value={category.id} disabled={isDisabled?.(category)}>
        {label(category)}
      </option>
    ))
    const main = group[0].path[0]
    return group.length > 1 ? (
      <optgroup key={main.id} label={main.name}>
        {options}
      </optgroup>
    ) : (
      options
    )
  })
}
