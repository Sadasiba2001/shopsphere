import { useState } from 'react'

import { APP_NAME, LOGO_IMAGE_URL } from '../../../config/brand'
import { useAuth } from '../../../hooks/useAuth'
import { ApiError, errorMessage } from '../../../services/api'
import { initiatePayment, reportPaymentFailure, syncPayment, verifyPayment } from '../../../services/paymentService'
import type { Order, Payment, PaymentCheckout } from '../../../types'
import { CheckoutUnavailableError, openRazorpayCheckout, type CheckoutOutcome } from '../../../utils/razorpayCheckout'

export type PaymentStage =
  | { name: 'idle' | 'starting' | 'open' | 'confirming' | 'paid' | 'cancelled' }
  | { name: 'failed' | 'unconfirmed'; message: string }

const PROCESSING_MESSAGE = 'Your bank is still processing this payment. Check again in a minute.'
const UNKNOWN_RESULT_MESSAGE = "We haven't received a result for this payment yet."
const SCRIPT_FAILED_MESSAGE = "The payment window couldn't be loaded. Check your connection and try again."

const PAID_STATUSES: Payment['status'][] = ['SUCCESS', 'REFUND_PENDING', 'PARTIALLY_REFUNDED', 'REFUNDED']

export function stageOf(payment: Payment | undefined): PaymentStage {
  if (!payment || payment.status === 'PENDING') {
    return { name: 'idle' }
  }
  if (PAID_STATUSES.includes(payment.status)) {
    return { name: 'paid' }
  }
  if (payment.status === 'PROCESSING') {
    return { name: 'unconfirmed', message: PROCESSING_MESSAGE }
  }
  return { name: 'failed', message: payment.failure_reason || 'The payment failed.' }
}

function startFailureMessage(error: unknown): string {
  return error instanceof CheckoutUnavailableError ? SCRIPT_FAILED_MESSAGE : errorMessage(error)
}

export function usePaymentFlow(order: Order, latestPayment: Payment | undefined) {
  const { user } = useAuth()
  const [stage, setStage] = useState<PaymentStage>(() => stageOf(latestPayment))
  const [paymentId, setPaymentId] = useState<number | null>(latestPayment?.id ?? null)

  const resolveOutcome = async (checkout: PaymentCheckout, outcome: CheckoutOutcome): Promise<PaymentStage> => {
    if (outcome.type === 'completed') {
      return stageOf(await verifyPayment(outcome.confirmation))
    }
    if (outcome.failedPaymentId) {
      return stageOf(await reportPaymentFailure(checkout.razorpay_order_id, outcome.failedPaymentId))
    }
    return { name: 'cancelled' }
  }

  const pay = async () => {
    setStage({ name: 'starting' })
    let checkout: PaymentCheckout
    let outcome: CheckoutOutcome
    try {
      checkout = await initiatePayment(order.id)
      setPaymentId(checkout.payment_id)
      setStage({ name: 'open' })
      outcome = await openRazorpayCheckout({
        key: checkout.razorpay_key_id,
        amount: checkout.amount,
        currency: checkout.currency,
        order_id: checkout.razorpay_order_id,
        name: APP_NAME,
        image: LOGO_IMAGE_URL,
        description: order.order_number,
        prefill: {
          name: order.delivery_address.full_name,
          email: user?.email,
          contact: order.delivery_address.phone,
        },
      })
    } catch (startFailure) {
      setStage({ name: 'failed', message: startFailureMessage(startFailure) })
      return
    }
    setStage({ name: 'confirming' })
    try {
      setStage(await resolveOutcome(checkout, outcome))
    } catch (confirmFailure) {
      setStage({ name: 'unconfirmed', message: errorMessage(confirmFailure) })
    }
  }

  const checkStatus = async () => {
    if (paymentId === null) {
      return
    }
    setStage({ name: 'confirming' })
    try {
      const payment = await syncPayment(paymentId)
      setStage(payment.status === 'PENDING' ? { name: 'failed', message: UNKNOWN_RESULT_MESSAGE } : stageOf(payment))
    } catch (syncFailure) {
      const message = syncFailure instanceof ApiError ? syncFailure.message : PROCESSING_MESSAGE
      setStage({ name: 'unconfirmed', message })
    }
  }

  return { stage, pay, checkStatus, canCheckStatus: paymentId !== null }
}
