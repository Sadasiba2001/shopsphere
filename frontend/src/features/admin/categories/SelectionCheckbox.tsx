interface SelectionCheckboxProps {
  label: string
  checked: boolean
  indeterminate?: boolean
  onChange: () => void
}

export function SelectionCheckbox({ label, checked, indeterminate = false, onChange }: SelectionCheckboxProps) {
  return (
    <input
      ref={(input) => {
        if (input) {
          input.indeterminate = indeterminate
        }
      }}
      type="checkbox"
      className="selection-checkbox"
      aria-label={label}
      checked={checked}
      onChange={onChange}
    />
  )
}
