import { useCallback, useEffect, useId, useLayoutEffect, useRef, useState, type ReactNode } from 'react'

import { Icon } from '../../../components/common/Icon'

const VIEWPORT_MARGIN = 8
const ANCHOR_GAP = 6
const CLOSE_DELAY_MS = 120

interface InfoTooltipProps {
  // Accessible name of the info button, e.g. "How to enter your name".
  label: string
  children: ReactNode
}

/**
 * Small "i" button that shows a pop-up on mouse hover, and toggles it on tap or keyboard.
 * The pop-up is fixed-positioned and clamped to the viewport so screen edges never cut it off.
 */
export function InfoTooltip({ label, children }: InfoTooltipProps) {
  const [open, setOpen] = useState(false)
  const rootRef = useRef<HTMLSpanElement>(null)
  const buttonRef = useRef<HTMLButtonElement>(null)
  const tipRef = useRef<HTMLDivElement>(null)
  const pointerTypeRef = useRef('')
  const closeTimerRef = useRef<number | undefined>(undefined)
  const tipId = useId()

  const cancelClose = () => window.clearTimeout(closeTimerRef.current)
  const show = () => {
    cancelClose()
    setOpen(true)
  }
  const hide = useCallback(() => {
    window.clearTimeout(closeTimerRef.current)
    setOpen(false)
  }, [])
  const hideSoon = () => {
    cancelClose()
    closeTimerRef.current = window.setTimeout(() => setOpen(false), CLOSE_DELAY_MS)
  }

  useEffect(() => () => window.clearTimeout(closeTimerRef.current), [])

  const placeTip = useCallback(() => {
    const button = buttonRef.current
    const tip = tipRef.current
    if (!button || !tip) {
      return
    }
    const anchor = button.getBoundingClientRect()
    const { width, height } = tip.getBoundingClientRect()
    const maxLeft = window.innerWidth - width - VIEWPORT_MARGIN
    const left = Math.max(VIEWPORT_MARGIN, Math.min(anchor.left + anchor.width / 2 - width / 2, maxLeft))
    const below = anchor.bottom + ANCHOR_GAP
    const above = anchor.top - ANCHOR_GAP - height
    const fitsBelow = below + height <= window.innerHeight - VIEWPORT_MARGIN
    const top = fitsBelow || above < VIEWPORT_MARGIN ? below : above
    tip.style.left = `${left}px`
    tip.style.top = `${top}px`
  }, [])

  useLayoutEffect(() => {
    if (open) {
      placeTip()
    }
  }, [open, placeTip])

  useEffect(() => {
    if (!open) {
      return
    }
    const handlePointerDown = (event: PointerEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        hide()
      }
    }
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        hide()
        buttonRef.current?.focus()
      }
    }
    document.addEventListener('pointerdown', handlePointerDown)
    document.addEventListener('keydown', handleKeyDown)
    window.addEventListener('resize', placeTip)
    window.addEventListener('scroll', placeTip, true)
    return () => {
      document.removeEventListener('pointerdown', handlePointerDown)
      document.removeEventListener('keydown', handleKeyDown)
      window.removeEventListener('resize', placeTip)
      window.removeEventListener('scroll', placeTip, true)
    }
  }, [open, hide, placeTip])

  return (
    <span
      ref={rootRef}
      className="info-tooltip-root"
      onPointerEnter={(event) => {
        if (event.pointerType === 'mouse') {
          show()
        }
      }}
      onPointerLeave={(event) => {
        if (event.pointerType === 'mouse') {
          hideSoon()
        }
      }}
      onBlur={(event) => {
        if (!rootRef.current?.contains(event.relatedTarget as Node | null)) {
          hide()
        }
      }}
    >
      <button
        ref={buttonRef}
        type="button"
        className="info-tooltip-button"
        aria-label={label}
        aria-expanded={open}
        aria-controls={tipId}
        aria-describedby={open ? tipId : undefined}
        onPointerDown={(event) => {
          pointerTypeRef.current = event.pointerType
        }}
        onClick={() => {
          // Mouse users already opened it by hovering, so a click keeps it open; tap and keyboard toggle it.
          if (pointerTypeRef.current === 'mouse') {
            show()
          } else {
            setOpen((current) => !current)
          }
          pointerTypeRef.current = ''
        }}
      >
        <Icon name="info" size={14} />
      </button>
      <div ref={tipRef} id={tipId} role="tooltip" className="info-tooltip" hidden={!open}>
        {children}
      </div>
    </span>
  )
}
