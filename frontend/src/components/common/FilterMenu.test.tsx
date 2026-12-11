import { screen } from '@testing-library/react'
import { beforeEach, expect, it } from 'vitest'

import { mockApi, page } from '../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../test/renderApp'

const LIST_PATH = '/inventory/admin/movements/'

beforeEach(signIn)

it('keeps the menu open for an invalid date range and other filters untouched when cleared', async () => {
  const api = mockApi({
    'GET /users/me/': { data: { user: userWithRole('ADMIN') } },
    [`GET ${LIST_PATH}`]: { data: page([]) },
  })
  const { user } = renderApp('/admin/inventory/movements?product=4&date_from=2026-03-10&date_to=2026-03-01')

  await user.click(await screen.findByRole('button', { name: 'Filter stock movements, 2 applied' }))
  expect(screen.getByText('The end date must be on or after the start date.')).toBeVisible()
  await user.click(screen.getByRole('button', { name: 'Apply filters' }))
  expect(screen.getByRole('form', { name: 'Filter stock movements' })).toBeVisible()

  await user.click(screen.getByRole('button', { name: 'Clear filters' }))
  expect(await screen.findByRole('button', { name: 'Filter stock movements' })).toBeInTheDocument()
  const query = api.sent('GET', LIST_PATH).at(-1)?.query
  expect([query?.get('product'), query?.get('date_from')]).toEqual(['4', null])
})
