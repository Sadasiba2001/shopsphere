import type { ReactNode } from 'react'

import { Alert } from '../ui/Alert'
import { Button } from '../ui/Button'

interface LoadErrorProps {
  title: string
  children: ReactNode
  onRetry: () => void
  onFirstPage?: () => void
}

export function LoadError({ title, children, onRetry, onFirstPage }: LoadErrorProps) {
  return (
    <Alert
      tone="error"
      title={title}
      action={
        <Button variant="secondary" onClick={onFirstPage ?? onRetry}>
          {onFirstPage ? 'Go to first page' : 'Try again'}
        </Button>
      }
    >
      {children}
    </Alert>
  )
}
