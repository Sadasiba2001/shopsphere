import { Icon } from './Icon'

interface FilterChipProps {
  label: string
  onClear: () => void
}

export function FilterChip({ label, onClear }: FilterChipProps) {
  return (
    <span className="filter-chip">
      {label}
      <button type="button" className="filter-chip-clear" onClick={onClear} aria-label={`Remove filter: ${label}`}>
        <Icon name="close" size={14} />
      </button>
    </span>
  )
}
