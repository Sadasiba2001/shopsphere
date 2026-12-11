export const RATINGS = [1, 2, 3, 4, 5]

export const RATING_LABELS: Record<number, string> = {
  1: 'Poor',
  2: 'Fair',
  3: 'Good',
  4: 'Very good',
  5: 'Excellent',
}

export function parseRating(value: string | null): number | undefined {
  const rating = Number(value)
  return value && RATINGS.includes(rating) ? rating : undefined
}
