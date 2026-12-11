import type { ReactNode } from 'react'

import { Rating } from '../../components/common/Rating'
import type { Review } from '../../types'
import { formatDate } from '../../utils/formatDate'

interface ReviewItemProps {
  review: Review
  heading?: ReactNode
  children?: ReactNode
}

export function ReviewItem({ review, heading, children }: ReviewItemProps) {
  return (
    <li className="review">
      {heading}
      <div className="review-header">
        <Rating value={review.rating} />
        {review.title && <strong>{review.title}</strong>}
      </div>
      {review.comment && <p className="text-pre-wrap">{review.comment}</p>}
      <p className="cell-secondary">
        {review.author} · {formatDate(review.created_at)}
      </p>
      {children}
    </li>
  )
}
