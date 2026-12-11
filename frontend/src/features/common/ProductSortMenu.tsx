import { Dropdown } from '../../components/common/Dropdown'
import { Icon } from '../../components/common/Icon'
import type { ProductOrdering } from '../../types'
import { ORDERING_OPTIONS } from './productFilters'

interface ProductSortMenuProps {
  value: ProductOrdering
  onChange: (value: ProductOrdering) => void
}

export function ProductSortMenu({ value, onChange }: ProductSortMenuProps) {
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
