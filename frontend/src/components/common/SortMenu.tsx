import { useFilterParams } from '../../hooks/useFilterParams'
import { parseOrdering, type SortOption } from '../../utils/queryParams'
import { Dropdown } from './Dropdown'
import { Icon } from './Icon'

interface SortMenuProps {
  label: string
  options: readonly SortOption[]
}

export function SortMenu({ label, options }: SortMenuProps) {
  const { searchParams, updateParams } = useFilterParams()
  const defaultValue = options[0].value
  const value = parseOrdering(searchParams.get('ordering'), options) ?? defaultValue
  const current = options.find((option) => option.value === value)

  return (
    <Dropdown iconOnly accessibleLabel={`${label}: ${current?.label}`} label={<Icon name="sort" size={18} />}>
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          className="dropdown-item"
          aria-pressed={option.value === value}
          onClick={() => updateParams({ ordering: option.value === defaultValue ? null : option.value })}
        >
          {option.label}
          {option.value === value && <Icon name="check" size={16} />}
        </button>
      ))}
    </Dropdown>
  )
}
