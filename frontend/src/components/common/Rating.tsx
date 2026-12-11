import { useId } from 'react'

import { RATING_LABELS, RATINGS } from './ratingScale'

function Star({ filled, size }: { filled: boolean; size: number }) {
  return (
    <svg
      className={filled ? 'star is-filled' : 'star'}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M12 2.5l2.9 6.2 6.6.8-4.9 4.6 1.3 6.7L12 17.5l-5.9 3.3 1.3-6.7L2.5 9.5l6.6-.8z" />
    </svg>
  )
}

export function Rating({ value, size = 16 }: { value: number; size?: number }) {
  return (
    <span className="rating" role="img" aria-label={`Rated ${value} out of 5`}>
      {RATINGS.map((rating) => (
        <Star key={rating} filled={rating <= Math.round(value)} size={size} />
      ))}
    </span>
  )
}

interface RatingInputProps {
  value: number
  onChange: (rating: number) => void
  error?: string
}

export function RatingInput({ value, onChange, error }: RatingInputProps) {
  const name = useId()
  return (
    <fieldset className="rating-input" aria-describedby={error ? `${name}-error` : undefined}>
      <legend className="form-label">Your rating</legend>
      <div className="rating-options">
        {RATINGS.map((rating) => (
          <label key={rating} title={RATING_LABELS[rating]}>
            <input
              type="radio"
              className="sr-only"
              name={name}
              value={rating}
              checked={value === rating}
              onChange={() => onChange(rating)}
            />
            <span className="sr-only">
              {rating} out of 5, {RATING_LABELS[rating]}
            </span>
            <Star filled={rating <= value} size={28} />
          </label>
        ))}
        {value > 0 && <span className="text-muted">{RATING_LABELS[value]}</span>}
      </div>
      {error && (
        <p id={`${name}-error`} className="field-error" role="alert">
          {error}
        </p>
      )}
    </fieldset>
  )
}
