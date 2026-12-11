import { screen, within } from '@testing-library/react'
import { beforeEach, describe, expect, it } from 'vitest'

import { adminReview } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

const review = adminReview()
const REVIEW_PATH = `/reviews/admin/${review.id}/`

beforeEach(signIn)

describe('review moderation', () => {
  it('filters the review list', async () => {
    const api = mockApi({
      'GET /users/me/': { data: { user: userWithRole('ADMIN') } },
      'GET /reviews/admin/': { data: page([review]) },
    })
    const { user } = renderApp('/admin/reviews')
    expect(await screen.findByText('Lovely saree')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Filter reviews' }))
    await user.selectOptions(screen.getByLabelText('Rating'), '1')
    await user.selectOptions(screen.getByLabelText('Status'), 'false')
    await user.click(screen.getByRole('button', { name: 'Apply filters' }))

    expect(await screen.findByText('Lovely saree')).toBeInTheDocument()
    const query = api.sent('GET', '/reviews/admin/').at(-1)?.query
    expect([query?.get('rating'), query?.get('is_active')]).toEqual(['1', 'false'])
  })

  it('requires a reason and records the deactivation', async () => {
    const hidden = adminReview({
      is_active: false,
      moderations: [
        {
          id: 1,
          is_active: false,
          reason: 'Offensive language',
          moderated_by: { id: 1, email: 'admin@example.com' },
          created_at: '2026-01-02T00:00:00Z',
        },
      ],
    })
    const api = mockApi({
      'GET /users/me/': { data: { user: userWithRole('ADMIN') } },
      [`GET ${REVIEW_PATH}`]: { data: { review } },
      [`POST ${REVIEW_PATH}deactivate/`]: { message: 'Review deactivated.', data: { review: hidden } },
    })
    const { user } = renderApp(`/admin/reviews/${review.id}`)

    await user.click(await screen.findByRole('button', { name: 'Deactivate review' }))
    const dialog = within(screen.getByRole('dialog'))
    await user.click(dialog.getByRole('button', { name: 'Deactivate review' }))
    expect(dialog.getByRole('alert')).toHaveTextContent('Enter a reason.')
    expect(api.sent('POST', `${REVIEW_PATH}deactivate/`)).toHaveLength(0)

    await user.type(dialog.getByLabelText('Reason'), 'Offensive language')
    await user.click(dialog.getByRole('button', { name: 'Deactivate review' }))

    expect(await screen.findByText('Review deactivated.')).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: 'Offensive language' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Activate review' })).toBeInTheDocument()
  })
})
