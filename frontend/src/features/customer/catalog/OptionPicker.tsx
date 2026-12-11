import type { ProductOption } from '../../../types'
import { optionsFor } from '../../../utils/productOptions'
import { ColorSwatch } from '../../common/ColorSwatch'
import type { OptionChoice } from './useOptionChoice'

interface OptionPickerProps {
  options: ProductOption[]
  choice: OptionChoice
  onChoose: (choice: Partial<OptionChoice>) => void
}

interface ChoiceButton {
  value: string
  swatch?: string | null
  inStock: boolean
  disabled: boolean
}

interface ChoiceGroupProps {
  name: string
  label: string
  selected: string
  buttons: ChoiceButton[]
  onSelect: (value: string) => void
}

function ChoiceGroup({ name, label, selected, buttons, onSelect }: ChoiceGroupProps) {
  return (
    <fieldset className="option-choices">
      <legend className="form-label">
        {label}
        {selected && `: ${selected}`}
      </legend>
      <div className="option-buttons">
        {buttons.map(({ value, swatch, inStock, disabled }) => (
          <label key={value} className={inStock ? 'option-button' : 'option-button is-sold-out'}>
            <input
              type="radio"
              name={name}
              value={value}
              checked={selected === value}
              disabled={disabled}
              onChange={() => onSelect(value)}
            />
            <span>
              {swatch !== undefined && <ColorSwatch swatch={swatch} />}
              {value}
              {!inStock && <span className="sr-only"> {disabled ? '(not available)' : '(out of stock)'}</span>}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}

export function OptionPicker({ options, choice, onChoose }: OptionPickerProps) {
  const colors = [...new Set(options.map((option) => option.color))].filter(Boolean)
  const sizes = [...new Set(options.map((option) => option.size))].filter(Boolean)

  const colorButtons = colors.map((color) => {
    const matches = optionsFor(options, { color })
    return { value: color, swatch: matches[0].swatch, inStock: matches.some((option) => option.in_stock), disabled: false }
  })
  const sizeButtons = sizes.map((size) => {
    const matches = optionsFor(options, choice.color ? { size, color: choice.color } : { size })
    return { value: size, inStock: matches.some((option) => option.in_stock), disabled: matches.length === 0 }
  })

  return (
    <div className="option-picker">
      {colors.length > 0 && (
        <ChoiceGroup
          name="product-colour"
          label="Colour"
          selected={choice.color}
          buttons={colorButtons}
          onSelect={(color) => onChoose({ color })}
        />
      )}
      {sizes.length > 0 && (
        <ChoiceGroup
          name="product-size"
          label="Size"
          selected={choice.size}
          buttons={sizeButtons}
          onSelect={(size) => onChoose({ size })}
        />
      )}
    </div>
  )
}
