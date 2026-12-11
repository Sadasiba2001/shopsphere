import { RATING_LABELS, RATINGS } from '../../components/common/ratingScale'
import { Select } from '../../components/ui/Input'

export function RatingFilter({ rating }: { rating?: number }) {
  return (
    <Select label="Rating" name="rating" defaultValue={rating ?? ''}>
      <option value="">All ratings</option>
      {RATINGS.map((option) => (
        <option key={option} value={option}>
          {option} – {RATING_LABELS[option]}
        </option>
      ))}
    </Select>
  )
}
