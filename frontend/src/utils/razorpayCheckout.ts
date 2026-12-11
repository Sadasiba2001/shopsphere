import type { PaymentConfirmation } from '../types'

const CHECKOUT_SCRIPT_URL = 'https://checkout.razorpay.com/v1/checkout.js'

interface RazorpayOptions {
  key: string
  amount: number
  currency: string
  order_id: string
  name: string
  image?: string
  description: string
  prefill: { name?: string; email?: string; contact?: string }
  handler: (response: PaymentConfirmation) => void
  modal: { ondismiss: () => void; confirm_close: boolean }
}

interface RazorpayInstance {
  open: () => void
  on: (event: 'payment.failed', handler: (response: RazorpayFailure) => void) => void
}

interface RazorpayFailure {
  error: { metadata?: { payment_id?: string } }
}

declare global {
  interface Window {
    Razorpay?: new (options: RazorpayOptions) => RazorpayInstance
  }
}

export type CheckoutDetails = Omit<RazorpayOptions, 'handler' | 'modal'>

export type CheckoutOutcome =
  | { type: 'completed'; confirmation: PaymentConfirmation }
  | { type: 'dismissed'; failedPaymentId?: string }

export class CheckoutUnavailableError extends Error {}

let scriptRequest: Promise<void> | null = null

function loadCheckoutScript(): Promise<void> {
  if (window.Razorpay) {
    return Promise.resolve()
  }
  scriptRequest ??= new Promise<void>((resolve, reject) => {
    const script = document.createElement('script')
    script.src = CHECKOUT_SCRIPT_URL
    script.async = true
    script.onload = () => resolve()
    script.onerror = () => {
      script.remove()
      scriptRequest = null
      reject(new CheckoutUnavailableError())
    }
    document.head.append(script)
  })
  return scriptRequest
}

export async function openRazorpayCheckout(details: CheckoutDetails): Promise<CheckoutOutcome> {
  await loadCheckoutScript()
  const Razorpay = window.Razorpay
  if (!Razorpay) {
    throw new CheckoutUnavailableError()
  }
  return new Promise((resolve) => {
    let failedPaymentId: string | undefined
    const checkout = new Razorpay({
      ...details,
      handler: (confirmation) => resolve({ type: 'completed', confirmation }),
      modal: { ondismiss: () => resolve({ type: 'dismissed', failedPaymentId }), confirm_close: true },
    })
    checkout.on('payment.failed', (response) => {
      failedPaymentId = response.error.metadata?.payment_id
    })
    checkout.open()
  })
}
