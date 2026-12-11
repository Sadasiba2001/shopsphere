import { useId, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes, type TextareaHTMLAttributes } from 'react'

type FieldWidth = 'short' | 'medium'

interface FieldProps {
  label: string
  error?: string
  helperText?: string
}

interface FieldShellProps extends FieldProps {
  fieldId: string
  fieldWidth?: FieldWidth
  children: ReactNode
  // Optional content shown beside the label (for example an info icon). Kept outside the <label>.
  labelAddon?: ReactNode
}

function FieldShell({ fieldId, fieldWidth, label, error, helperText, children, labelAddon }: FieldShellProps) {
  const labelElement = (
    <label className="form-label" htmlFor={fieldId}>
      {label}
    </label>
  )
  return (
    <div className={fieldWidth ? `form-field is-${fieldWidth}` : 'form-field'}>
      {labelAddon ? (
        <div className="form-label-row">
          {labelElement}
          {labelAddon}
        </div>
      ) : (
        labelElement
      )}
      {children}
      {error ? (
        <p id={`${fieldId}-message`} className="field-error" role="alert">
          {error}
        </p>
      ) : (
        helperText && (
          <p id={`${fieldId}-message`} className="helper-text">
            {helperText}
          </p>
        )
      )}
    </div>
  )
}

function useFieldId(id: string | undefined) {
  const generatedId = useId()
  return id ?? generatedId
}

function describedBy(fieldId: string, { error, helperText }: FieldProps) {
  return error || helperText ? `${fieldId}-message` : undefined
}

export function Input({
  label,
  error,
  helperText,
  fieldWidth,
  labelAddon,
  id,
  className,
  ...rest
}: FieldProps & { fieldWidth?: FieldWidth; labelAddon?: ReactNode } & InputHTMLAttributes<HTMLInputElement>) {
  const fieldId = useFieldId(id)
  return (
    <FieldShell
      fieldId={fieldId}
      fieldWidth={fieldWidth}
      label={label}
      error={error}
      helperText={helperText}
      labelAddon={labelAddon}
    >
      <input
        id={fieldId}
        className={['input', className ?? ''].filter(Boolean).join(' ')}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(fieldId, { label, error, helperText })}
        {...rest}
      />
    </FieldShell>
  )
}

export function Select({
  label,
  error,
  helperText,
  fieldWidth,
  id,
  className,
  children,
  ...rest
}: FieldProps & { fieldWidth?: FieldWidth } & SelectHTMLAttributes<HTMLSelectElement>) {
  const fieldId = useFieldId(id)
  return (
    <FieldShell fieldId={fieldId} fieldWidth={fieldWidth} label={label} error={error} helperText={helperText}>
      <select
        id={fieldId}
        className={['select', className ?? ''].filter(Boolean).join(' ')}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(fieldId, { label, error, helperText })}
        {...rest}
      >
        {children}
      </select>
    </FieldShell>
  )
}

export function TextArea({
  label,
  error,
  helperText,
  id,
  className,
  ...rest
}: FieldProps & TextareaHTMLAttributes<HTMLTextAreaElement>) {
  const fieldId = useFieldId(id)
  return (
    <FieldShell fieldId={fieldId} label={label} error={error} helperText={helperText}>
      <textarea
        id={fieldId}
        className={['textarea', className ?? ''].filter(Boolean).join(' ')}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy(fieldId, { label, error, helperText })}
        {...rest}
      />
    </FieldShell>
  )
}
