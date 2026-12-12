import { Link } from 'react-router-dom'

import { Alert } from '../../../components/ui/Alert'
import type { AssistantAnswer } from '../../../types'
import { ProductGrid } from '../catalog/ProductGrid'

const MAX_PRODUCTS_SHOWN = 8

export interface AssistantExchange {
  id: number
  question: string
  answer?: AssistantAnswer
  error?: string
  limitReached?: boolean
}

interface AssistantTurnProps {
  exchange: AssistantExchange
  signedIn: boolean
}

export function AssistantTurn({ exchange, signedIn }: AssistantTurnProps) {
  const { question, answer, error, limitReached } = exchange

  return (
    <li className="assistant-turn">
      <p className="assistant-question">
        <span className="sr-only">You asked: </span>
        {question}
      </p>
      {!answer && !error && (
        <p className="assistant-reply assistant-pending" role="status">
          Looking for products…
        </p>
      )}
      {error && (
        <Alert tone="error">
          {error}
          {limitReached && !signedIn && (
            <>
              {' '}
              <Link to="/login">Sign in</Link> to ask more questions.
            </>
          )}
        </Alert>
      )}
      {answer && (
        <div className="assistant-answer">
          <p className="assistant-reply text-pre-wrap">{answer.reply}</p>
          {answer.broadened && (
            <p className="helper-text">No exact matches, so these results use a wider search.</p>
          )}
          {answer.products.length > 0 && (
            <ProductGrid
              products={answer.products.slice(0, MAX_PRODUCTS_SHOWN)}
              label={`Products for: ${question}`}
            />
          )}
        </div>
      )}
    </li>
  )
}
