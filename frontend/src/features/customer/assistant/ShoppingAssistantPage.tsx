import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'

import { Icon } from '../../../components/common/Icon'
import { PageHeader } from '../../../components/common/PageHeader'
import { Alert } from '../../../components/ui/Alert'
import { Button } from '../../../components/ui/Button'
import { TextArea } from '../../../components/ui/Input'
import { useAuth } from '../../../hooks/useAuth'
import { askShoppingAssistant } from '../../../services/aiAssistantService'
import { ApiError, errorMessage } from '../../../services/api'
import { AssistantTurn, type AssistantExchange } from './AssistantTurn'

const MAX_MESSAGE_LENGTH = 500
const MAX_EXCHANGES = 10
const TOO_MANY_REQUESTS = 429
const LIMIT_MESSAGE = "You've reached the limit for assistant questions for now. Please try again later."
const FALLBACK_ERROR = "The assistant couldn't answer right now. Please try again."
const SUGGESTIONS = [
  'A cotton saree under ₹2,000',
  'Gift ideas for my mother',
  'Show me in-stock items on sale',
]

export interface AssistantProductContext {
  id: number
  name: string
}

interface AssistantLocationState {
  product?: AssistantProductContext
}

export function ShoppingAssistantPage() {
  const { user, status } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [product, setProduct] = useState<AssistantProductContext | undefined>(
    () => (location.state as AssistantLocationState | null)?.product,
  )
  const [message, setMessage] = useState('')
  const [messageError, setMessageError] = useState<string>()
  const [exchanges, setExchanges] = useState<AssistantExchange[]>([])
  const [asking, setAsking] = useState(false)
  const nextId = useRef(1)
  const latest = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (exchanges.length > 0) {
      latest.current?.scrollIntoView?.({ behavior: 'smooth', block: 'end' })
    }
  }, [exchanges.length])

  const signedIn = status === 'authenticated' && user !== null
  const isShopper = !signedIn || user?.role === 'CUSTOMER'

  const header = (
    <PageHeader
      title="Shopping assistant"
      description="Describe what you're looking for and get suggestions from our catalogue."
    />
  )

  if (!isShopper) {
    return (
      <div className="store-page">
        {header}
        <Alert tone="info">The shopping assistant is for shoppers. Sign in with a customer account to use it.</Alert>
      </div>
    )
  }

  const updateExchange = (id: number, changes: Partial<AssistantExchange>) =>
    setExchanges((current) => current.map((exchange) => (exchange.id === id ? { ...exchange, ...changes } : exchange)))

  const ask = async (question: string) => {
    const trimmed = question.trim()
    if (!trimmed) {
      setMessageError('Type a question for the assistant.')
      return
    }
    const id = nextId.current++
    setExchanges((current) => [...current, { id, question: trimmed }].slice(-MAX_EXCHANGES))
    setMessage('')
    setMessageError(undefined)
    setAsking(true)
    try {
      const answer = await askShoppingAssistant(trimmed, product ? [product.id] : [])
      updateExchange(id, { answer })
    } catch (error) {
      const limitReached = error instanceof ApiError && error.status === TOO_MANY_REQUESTS
      updateExchange(id, { error: limitReached ? LIMIT_MESSAGE : errorMessage(error, FALLBACK_ERROR), limitReached })
    } finally {
      setAsking(false)
    }
  }

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!asking) {
      void ask(message)
    }
  }

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      event.currentTarget.form?.requestSubmit()
    }
  }

  const clearProduct = () => {
    setProduct(undefined)
    navigate(location.pathname, { replace: true, state: null })
  }

  return (
    <div className="store-page assistant-page">
      {header}

      <section className="card assistant-card">
        {exchanges.length === 0 ? (
          <div className="assistant-empty">
            <p>Try asking:</p>
            <div className="assistant-suggestions">
              {SUGGESTIONS.map((suggestion) => (
                <button
                  key={suggestion}
                  type="button"
                  className="assistant-suggestion"
                  onClick={() => void ask(suggestion)}
                  disabled={asking}
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <ol className="assistant-conversation" aria-live="polite" aria-label="Conversation">
            {exchanges.map((exchange) => (
              <AssistantTurn key={exchange.id} exchange={exchange} signedIn={signedIn} />
            ))}
          </ol>
        )}
        <div ref={latest} />

        <form className="assistant-form" onSubmit={handleSubmit} noValidate>
          {product && (
            <div className="filter-chips">
              <span className="filter-chip">
                Asking about {product.name}
                <button
                  type="button"
                  className="filter-chip-clear"
                  onClick={clearProduct}
                  aria-label={`Stop asking about ${product.name}`}
                >
                  <Icon name="close" size={14} />
                </button>
              </span>
            </div>
          )}
          <TextArea
            label="Your question"
            value={message}
            onChange={(event) => {
              setMessage(event.target.value)
              setMessageError(undefined)
            }}
            onKeyDown={handleKeyDown}
            maxLength={MAX_MESSAGE_LENGTH}
            rows={2}
            error={messageError}
            helperText={`${message.length}/${MAX_MESSAGE_LENGTH}. Press Enter to send, Shift+Enter for a new line.`}
            placeholder="For example: a lightweight kurta for summer under ₹1,500"
          />
          <div className="assistant-form-actions">
            <p className="helper-text">
              Answers are written by AI from our product list. Check the product page before you buy.
            </p>
            <Button type="submit" loading={asking}>
              Ask
            </Button>
          </div>
        </form>
      </section>

      {!signedIn && (
        <p className="helper-text">
          <Link to="/login">Sign in</Link> to ask more questions each day.
        </p>
      )}
    </div>
  )
}
