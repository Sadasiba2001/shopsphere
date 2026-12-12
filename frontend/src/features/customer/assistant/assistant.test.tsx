import { screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { managedProduct } from '../../../test/fixtures'
import { mockApi, page } from '../../../test/mockApi'
import { renderApp, signIn, userWithRole } from '../../../test/renderApp'
import type { AssistantAnswer } from '../../../types'

const ASSISTANT = 'POST /ai/shopping-assistant/'
const saree = managedProduct({ id: 7, name: 'Cotton Saree', slug: 'cotton-saree' })

function answer(overrides: Partial<AssistantAnswer> = {}): AssistantAnswer {
  return {
    reply: 'The Cotton Saree fits your budget.',
    recommended_product_ids: [saree.id],
    search: {
      keywords: ['saree'],
      category_id: null,
      category_name: null,
      brand: null,
      min_price: null,
      max_price: '2000.00',
      in_stock_only: false,
      sort: 'relevance',
    },
    broadened: false,
    products: [saree],
    ...overrides,
  }
}

describe('shopping assistant', () => {
  it('answers a guest question with matching products', async () => {
    const api = mockApi({ [ASSISTANT]: { data: answer() } })
    const { user } = renderApp('/assistant')

    await user.type(await screen.findByLabelText(/^Your question/), 'A cotton saree under 2000')
    await user.click(screen.getByRole('button', { name: 'Ask' }))

    expect(await screen.findByText('The Cotton Saree fits your budget.')).toBeInTheDocument()
    const products = screen.getByRole('list', { name: 'Products for: A cotton saree under 2000' })
    expect(within(products).getByText('Cotton Saree')).toBeInTheDocument()
    expect(api.sent('POST', '/ai/shopping-assistant/')[0].body).toEqual({
      message: 'A cotton saree under 2000',
      product_ids: [],
    })
  })

  it('sends a suggested question and shows the wider-search note', async () => {
    const api = mockApi({ [ASSISTANT]: { data: answer({ broadened: true }) } })
    const { user } = renderApp('/assistant')

    await user.click(await screen.findByRole('button', { name: 'Gift ideas for my mother' }))

    expect(await screen.findByText(/these results use a wider search/)).toBeInTheDocument()
    expect(api.sent('POST', '/ai/shopping-assistant/')[0].body).toMatchObject({ message: 'Gift ideas for my mother' })
  })

  it('sends the question with Enter and keeps Shift+Enter for new lines', async () => {
    const api = mockApi({ [ASSISTANT]: { data: answer() } })
    const { user } = renderApp('/assistant')
    const input = await screen.findByLabelText(/^Your question/)

    await user.type(input, 'line one{Shift>}{Enter}{/Shift}line two')
    expect(api.sent('POST', '/ai/shopping-assistant/')).toHaveLength(0)
    await user.type(input, '{Enter}')

    await waitFor(() => expect(api.sent('POST', '/ai/shopping-assistant/')).toHaveLength(1))
    expect(api.sent('POST', '/ai/shopping-assistant/')[0].body).toMatchObject({ message: 'line one\nline two' })
  })

  it('asks for a question before sending', async () => {
    const api = mockApi({})
    const { user } = renderApp('/assistant')

    await user.click(await screen.findByRole('button', { name: 'Ask' }))

    expect(await screen.findByText('Type a question for the assistant.')).toBeInTheDocument()
    expect(api.sent('POST', '/ai/shopping-assistant/')).toHaveLength(0)
  })

  it('explains the daily limit and offers sign-in to guests', async () => {
    mockApi({ [ASSISTANT]: { status: 429, message: 'Request was throttled. Expected available in 3600 seconds.' } })
    const { user } = renderApp('/assistant')

    await user.type(await screen.findByLabelText(/^Your question/), 'Sarees')
    await user.click(screen.getByRole('button', { name: 'Ask' }))

    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent("You've reached the limit for assistant questions for now.")
    expect(within(alert).getByRole('link', { name: 'Sign in' })).toBeInTheDocument()
  })

  it('shows the service message when AI is unavailable', async () => {
    mockApi({ [ASSISTANT]: { status: 503, message: 'AI features are turned off.' } })
    const { user } = renderApp('/assistant')

    await user.type(await screen.findByLabelText(/^Your question/), 'Sarees')
    await user.click(screen.getByRole('button', { name: 'Ask' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('AI features are turned off.')
  })

  it('lets signed-in customers use the assistant', async () => {
    signIn()
    const api = mockApi({
      'GET /users/me/': { data: { user: userWithRole('CUSTOMER') } },
      [ASSISTANT]: { data: answer() },
    })
    const { user } = renderApp('/assistant')

    await user.type(await screen.findByLabelText(/^Your question/), 'Sarees')
    await user.click(screen.getByRole('button', { name: 'Ask' }))

    expect(await screen.findByText('The Cotton Saree fits your budget.')).toBeInTheDocument()
    expect(api.sent('POST', '/ai/shopping-assistant/')).toHaveLength(1)
  })

  it('tells sellers the assistant is for shoppers', async () => {
    signIn()
    mockApi({ 'GET /users/me/': { data: { user: userWithRole('SELLER') } } })
    renderApp('/assistant')

    expect(await screen.findByText(/The shopping assistant is for shoppers/)).toBeInTheDocument()
    expect(screen.queryByLabelText(/^Your question/)).not.toBeInTheDocument()
  })

  it('asks about the product opened from its detail page', async () => {
    const api = mockApi({
      'GET /products/cotton-saree/': { data: { product: saree } },
      'GET /products/': { data: page([]) },
      'GET /shops/shop-1/products/': { data: page([]) },
      [ASSISTANT]: { data: answer() },
    })
    const { user } = renderApp('/products/cotton-saree')

    await user.click(await screen.findByRole('link', { name: 'Ask the AI assistant about this product' }))
    expect(await screen.findByText('Asking about Cotton Saree')).toBeInTheDocument()
    await user.type(screen.getByLabelText(/^Your question/), 'Is it good for summer?')
    await user.click(screen.getByRole('button', { name: 'Ask' }))

    await waitFor(() => expect(api.sent('POST', '/ai/shopping-assistant/')).toHaveLength(1))
    expect(api.sent('POST', '/ai/shopping-assistant/')[0].body).toEqual({
      message: 'Is it good for summer?',
      product_ids: [saree.id],
    })
  })

  it('shows the Ask AI link to guests but not to sellers', async () => {
    mockApi({})
    const guest = renderApp('/')
    expect((await screen.findAllByRole('link', { name: 'Ask AI' })).length).toBeGreaterThan(0)
    guest.unmount()

    signIn()
    mockApi({ 'GET /users/me/': { data: { user: userWithRole('SELLER') } } })
    renderApp('/')
    await screen.findByRole('button', { name: 'My account' })
    expect(screen.queryByRole('link', { name: 'Ask AI' })).not.toBeInTheDocument()
  })
})
