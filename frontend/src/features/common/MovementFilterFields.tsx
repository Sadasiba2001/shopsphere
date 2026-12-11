import { Input, Select } from '../../components/ui/Input'
import type { MovementType } from '../../types'
import { MOVEMENT_TYPE_LABELS, MOVEMENT_TYPES } from './movementTypes'

interface MovementFilterFieldsProps {
  movementType?: MovementType
  dateFrom?: string
  dateTo?: string
  dateError?: string
}

export function MovementFilterFields({ movementType, dateFrom, dateTo, dateError }: MovementFilterFieldsProps) {
  return (
    <>
      <Select label="Type" name="movement_type" defaultValue={movementType ?? ''}>
        <option value="">All types</option>
        {MOVEMENT_TYPES.map((type) => (
          <option key={type} value={type}>
            {MOVEMENT_TYPE_LABELS[type]}
          </option>
        ))}
      </Select>
      <Input label="From" name="date_from" type="date" defaultValue={dateFrom ?? ''} />
      <Input label="To" name="date_to" type="date" defaultValue={dateTo ?? ''} error={dateError} />
    </>
  )
}
