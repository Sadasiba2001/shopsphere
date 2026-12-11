import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState, type KeyboardEvent } from 'react'

import { Icon, type IconName } from './Icon'

const VIEWPORT_MARGIN = 8
const ANCHOR_GAP = 4

export interface RowAction {
  label: string
  icon: IconName
  onSelect: () => void
  tone?: 'danger' | 'success'
}

interface RowActionsMenuProps {
  // Accessible name of the ⋮ button, e.g. "Actions for Baby Care".
  label: string
  actions: RowAction[]
}

/**
 * Three-dot (⋮) button that opens a small menu of row actions.
 * The menu is fixed-positioned so a scrolling table container never clips it,
 * opens below the button (or above when there's no room) and stays inside the viewport.
 */
export function RowActionsMenu({ label, actions }: RowActionsMenuProps) {
  const [open, setOpen] = useState(false)
  const rootRef = useRef<HTMLDivElement>(null)
  const buttonRef = useRef<HTMLButtonElement>(null)
  const menuRef = useRef<HTMLDivElement>(null)
  const menuId = useId()

  const close = useCallback((restoreFocus: boolean) => {
    setOpen(false)
    if (restoreFocus) {
      buttonRef.current?.focus()
    }
  }, [])

  const placeMenu = useCallback(() => {
    const button = buttonRef.current
    const menu = menuRef.current
    if (!button || !menu) {
      return
    }
    const anchor = button.getBoundingClientRect()
    const { width, height } = menu.getBoundingClientRect()
    const maxLeft = window.innerWidth - width - VIEWPORT_MARGIN
    const left = Math.max(VIEWPORT_MARGIN, Math.min(anchor.right - width, maxLeft))
    const below = anchor.bottom + ANCHOR_GAP
    const above = anchor.top - ANCHOR_GAP - height
    const fitsBelow = below + height <= window.innerHeight - VIEWPORT_MARGIN
    menu.style.left = `${left}px`
    menu.style.top = `${fitsBelow || above < VIEWPORT_MARGIN ? below : above}px`
  }, [])

  useLayoutEffect(() => {
    if (open) {
      placeMenu()
      menuRef.current?.querySelector<HTMLButtonElement>('[role="menuitem"]')?.focus()
    }
  }, [open, placeMenu])

  useEffect(() => {
    if (!open) {
      return
    }
    const handlePointerDown = (event: PointerEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        close(false)
      }
    }
    document.addEventListener('pointerdown', handlePointerDown)
    window.addEventListener('resize', placeMenu)
    window.addEventListener('scroll', placeMenu, true)
    return () => {
      document.removeEventListener('pointerdown', handlePointerDown)
      window.removeEventListener('resize', placeMenu)
      window.removeEventListener('scroll', placeMenu, true)
    }
  }, [open, close, placeMenu])

  const handleMenuKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const items = Array.from(menuRef.current?.querySelectorAll<HTMLButtonElement>('[role="menuitem"]') ?? [])
    const index = items.indexOf(document.activeElement as HTMLButtonElement)
    if (event.key === 'Escape') {
      event.preventDefault()
      close(true)
    } else if (event.key === 'Tab') {
      close(false)
    } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      const step = event.key === 'ArrowDown' ? 1 : -1
      items[(index + step + items.length) % items.length]?.focus()
    } else if (event.key === 'Home' || event.key === 'End') {
      event.preventDefault()
      items[event.key === 'Home' ? 0 : items.length - 1]?.focus()
    }
  }

  return (
    <div className="row-actions" ref={rootRef}>
      <button
        ref={buttonRef}
        type="button"
        className="row-actions-toggle"
        aria-label={label}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((current) => !current)}
      >
        <Icon name="moreVertical" size={18} />
      </button>
      <div
        ref={menuRef}
        id={menuId}
        role="menu"
        aria-label={label}
        className="dropdown-menu row-actions-menu"
        hidden={!open}
        onKeyDown={handleMenuKeyDown}
      >
        {actions.map((action) => (
          <button
            key={action.label}
            type="button"
            role="menuitem"
            className={['dropdown-item', action.tone ? `is-${action.tone}` : ''].filter(Boolean).join(' ')}
            onClick={() => {
              close(false)
              action.onSelect()
            }}
          >
            <Icon name={action.icon} size={16} />
            {action.label}
          </button>
        ))}
      </div>
    </div>
  )
}
