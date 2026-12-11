import { useState, type MouseEvent, type ReactNode } from 'react'

import { useFilterParams } from '../../hooks/useFilterParams'
import { Button } from '../ui/Button'
import { Dropdown } from './Dropdown'
import { Icon } from './Icon'

export type FilterValues = Record<string, string>
export type FilterErrors = Record<string, string | undefined>

interface FilterPanelProps {
  label: string
  initialErrors: FilterErrors
  clearDisabled: boolean
  validate: (values: FilterValues) => FilterErrors
  onApply: (values: FilterValues) => void
  onClear: () => void
  children: ReactNode | ((errors: FilterErrors) => ReactNode)
}

function FilterPanel({ label, initialErrors, clearDisabled, validate, onApply, onClear, children }: FilterPanelProps) {
  const [errors, setErrors] = useState(initialErrors)

  const apply = (event: MouseEvent<HTMLButtonElement>) => {
    event.preventDefault()
    const form = event.currentTarget.form
    if (!form) {
      return
    }
    const values: FilterValues = {}
    new FormData(form).forEach((value, key) => {
      values[key] = String(value).trim()
    })
    const nextErrors = validate(values)
    setErrors(nextErrors)
    if (Object.values(nextErrors).some(Boolean)) {
      event.stopPropagation()
      return
    }
    onApply(values)
  }

  return (
    <form className="filter-popover" aria-label={label} noValidate>
      <div className="filter-popover-fields">{typeof children === 'function' ? children(errors) : children}</div>
      <div className="filter-popover-actions">
        <Button variant="secondary" onClick={onClear} disabled={clearDisabled}>
          Clear filters
        </Button>
        <Button type="submit" onClick={apply}>
          Apply filters
        </Button>
      </div>
    </form>
  )
}

interface FilterMenuProps {
  label: string
  filterKeys: string[]
  validate?: (values: FilterValues) => FilterErrors
  children: FilterPanelProps['children']
}

const noErrors = (): FilterErrors => ({})

export function FilterMenu({ label, filterKeys, validate = noErrors, children }: FilterMenuProps) {
  const { searchParams, updateParams, clearParams } = useFilterParams()
  const activeCount = filterKeys.filter((key) => searchParams.has(key)).length

  return (
    <Dropdown
      iconOnly
      accessibleLabel={activeCount > 0 ? `${label}, ${activeCount} applied` : label}
      label={
        <>
          <Icon name="filter" size={18} />
          {activeCount > 0 && <span className="dropdown-icon-count">{activeCount}</span>}
        </>
      }
    >
      <FilterPanel
        key={searchParams.toString()}
        label={label}
        initialErrors={validate(Object.fromEntries(searchParams))}
        clearDisabled={activeCount === 0}
        validate={validate}
        onApply={updateParams}
        onClear={() => clearParams(filterKeys)}
      >
        {children}
      </FilterPanel>
    </Dropdown>
  )
}
