import { screen } from '@testing-library/react'
import { beforeEach, expect, it } from 'vitest'

import { mockApi } from '../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../test/renderApp'

beforeEach(signIn)

it('explains the sign-out after the password is changed', async () => {
  mockApi({
    'GET /users/me/': { data: { user: userWithRole('SELLER') } },
    'POST /users/change-password/': { message: 'Password changed. Please sign in again.', data: null },
  })
  const { user } = renderApp('/seller/profile')

  await user.type(await screen.findByLabelText(/^Current password/), 'old-secret-pass')
  await user.type(screen.getByLabelText(/^New password/), 'new-secret-pass')
  await user.type(screen.getByLabelText(/^Confirm new password/), 'new-secret-pass')
  await user.click(screen.getByRole('button', { name: 'Change password' }))

  expect(await screen.findByText('Password changed. Please sign in again.')).toBeInTheDocument()
})
