import { useEffect, useId, useRef, useState, type ReactNode } from 'react'

import { Icon } from './Icon'

interface DropdownProps {
  label: ReactNode
  accessibleLabel?: string
  buttonClassName?: string
  align?: 'start' | 'end'
  iconOnly?: boolean
  children: ReactNode
}

export function Dropdown({
  label,
  accessibleLabel,
  buttonClassName,
  align = 'end',
  iconOnly = false,
  children,
}: DropdownProps) {
  const [open, setOpen] = useState(false)
  const rootRef = useRef<HTMLDivElement>(null)
  const buttonRef = useRef<HTMLButtonElement>(null)
  const menuId = useId()

  useEffect(() => {
    if (!open) {
      return
    }
    const handlePointerDown = (event: PointerEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        setOpen(false)
      }
    }
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setOpen(false)
        buttonRef.current?.focus()
      }
    }
    document.addEventListener('pointerdown', handlePointerDown)
    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('pointerdown', handlePointerDown)
      document.removeEventListener('keydown', handleKeyDown)
    }
  }, [open])

  return (
    <div className="dropdown" ref={rootRef}>
      <button
        ref={buttonRef}
        type="button"
        className={[iconOnly ? 'btn btn-secondary btn-icon dropdown-icon' : 'dropdown-toggle', buttonClassName ?? ''].filter(Boolean).join(' ')}
        aria-expanded={open}
        aria-controls={menuId}
        aria-label={accessibleLabel}
        title={iconOnly ? accessibleLabel : undefined}
        onClick={() => setOpen((current) => !current)}
      >
        {label}
        {!iconOnly && <Icon name="chevronDown" size={16} />}
      </button>
      <div
        id={menuId}
        className={`dropdown-menu dropdown-menu-${align}`}
        hidden={!open}
        onClick={(event) => {
          if ((event.target as HTMLElement).closest('a, button')) {
            setOpen(false)
          }
        }}
      >
        {children}
      </div>
    </div>
  )
}
