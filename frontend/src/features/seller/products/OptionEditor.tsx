import { useState } from 'react'

import { PageLoader } from '../../../components/common/PageLoader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { Select } from '../../../components/ui/Input'
import { useAsync } from '../../../hooks/useAsync'
import { getOptionChoices } from '../../../services/optionChoicesService'
import { optionLabel } from '../../../utils/productOptions'
import { ColorSwatch } from '../../common/ColorSwatch'
import { draftRows, type OptionDraft } from './optionDraft'

interface OptionEditorProps {
  draft: OptionDraft
  onChange: (draft: OptionDraft) => void
  existingKeys?: string[]
  error?: string | null
  disabled?: boolean
}

function toggled(values: string[], value: string, order: string[]): string[] {
  const next = values.includes(value) ? values.filter((current) => current !== value) : [...values, value]
  return order.filter((current) => next.includes(current))
}

export function OptionEditor({ draft, onChange, existingKeys = [], error, disabled = false }: OptionEditorProps) {
  const { data: choices, error: loadError, loading, reload } = useAsync(getOptionChoices)
  const [groupName, setGroupName] = useState<string | null>(null)

  if (loading) {
    return <PageLoader label="Loading sizes and colours" />
  }

  if (loadError || !choices) {
    return (
      <Alert
        tone="error"
        title="Sizes and colours couldn't be loaded."
        action={
          <Button variant="secondary" onClick={reload}>
            Try again
          </Button>
        }
      >
        {loadError}
      </Alert>
    )
  }

  const allSizes = choices.size_groups.flatMap((group) => group.sizes)
  const allColors = choices.colors.map((color) => color.name)
  const group = choices.size_groups.find((current) => current.name === groupName) ?? choices.size_groups[0]
  const rows = draftRows(draft, existingKeys)

  const changeChoices = (changes: Partial<OptionDraft>) => onChange({ ...draft, ...changes, excluded: [] })

  return (
    <div className="option-editor">
      <fieldset className="option-choices" disabled={disabled}>
        <legend className="form-label">Sizes</legend>
        <Select label="Size type" value={group.name} onChange={(event) => setGroupName(event.target.value)}>
          {choices.size_groups.map(({ name }) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </Select>
        <div className="option-buttons">
          {group.sizes.map((size) => (
            <label key={size} className="option-button">
              <input
                type="checkbox"
                checked={draft.sizes.includes(size)}
                onChange={() => changeChoices({ sizes: toggled(draft.sizes, size, allSizes) })}
              />
              <span>{size}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <fieldset className="option-choices" disabled={disabled}>
        <legend className="form-label">Colours</legend>
        <div className="option-buttons">
          {choices.colors.map(({ name, swatch }) => (
            <label key={name} className="option-button">
              <input
                type="checkbox"
                checked={draft.colors.includes(name)}
                onChange={() => changeChoices({ colors: toggled(draft.colors, name, allColors) })}
              />
              <span>
                <ColorSwatch swatch={swatch} />
                {name}
              </span>
            </label>
          ))}
        </div>
      </fieldset>

      {rows.length > 0 && (
        <fieldset className="option-choices" disabled={disabled}>
          <legend className="form-label">Stock for each option</legend>
          <ul className="option-stock">
            {rows.map((row) => {
              const label = optionLabel(row)
              return (
                <li key={row.key}>
                  <span>{label}</span>
                  <input
                    className="input"
                    type="number"
                    inputMode="numeric"
                    min={0}
                    step={1}
                    value={row.stock}
                    aria-label={`Stock for ${label}`}
                    onChange={(event) =>
                      onChange({ ...draft, stock: { ...draft.stock, [row.key]: event.target.value } })
                    }
                  />
                  <button
                    type="button"
                    className="link-button"
                    aria-label={`Leave out ${label}`}
                    onClick={() => onChange({ ...draft, excluded: [...draft.excluded, row.key] })}
                  >
                    Leave out
                  </button>
                </li>
              )
            })}
          </ul>
        </fieldset>
      )}

      {error && (
        <p className="field-error" role="alert">
          {error}
        </p>
      )}
    </div>
  )
}
