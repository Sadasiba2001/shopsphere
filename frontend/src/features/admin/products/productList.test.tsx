import { screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, it } from 'vitest'

import { managedProduct } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'

beforeEach(signIn)

it('filters archived products and labels them in both views', async () => {
  const archived = managedProduct({ is_active: false, archived_at: '2026-01-01T10:00:00Z' })
  const api = mockApi({
    'GET /users/me/': { data: { user: userWithRole('ADMIN') } },
    'GET /categories/admin/tree/': { data: { categories: [] } },
    'GET /products/admin/': { data: page([archived]) },
  })
  const { user } = renderApp('/admin/products')

  await user.click(await screen.findByRole('button', { name: 'Filter products' }))
  await user.selectOptions(screen.getByLabelText('Status'), 'archived')
  await user.click(screen.getByRole('button', { name: 'Apply filters' }))

  await waitFor(() =>
    expect(api.sent('GET', '/products/admin/').some((request) => request.query.get('archived') === 'true')).toBe(true),
  )
  expect(await screen.findByText('Archived', { selector: '.badge' })).toBeInTheDocument()

  await user.click(screen.getByRole('button', { name: 'Grid view' }))
  expect(await screen.findByRole('list', { name: 'Products' })).toHaveTextContent('Archived')
})
