from src.notifications_app.services.templated_notifications import MessageNotifications, frontend_link


class PaymentEmails(MessageNotifications):

    def send_payment_received(self, payment):
        order = payment.order
        return self._send_message(
            "payment.received",
            payment.customer,
            f"Payment received for order {order.order_number}",
            [f"We received your payment of ₹{payment.amount} for order {order.order_number}."],
            frontend_link(f"/my-orders/{order.id}"),
            "View my order",
        )

    def send_payment_failed(self, payment):
        order = payment.order
        return self._send_message(
            "payment.failed",
            payment.customer,
            f"Payment failed for order {order.order_number}",
            [
                f"Your payment of ₹{payment.amount} for order {order.order_number} didn't go through.",
                "Your order is saved and you can try again.",
            ],
            frontend_link(f"/my-orders/{order.id}/payment"),
            "Try again",
        )

    def send_refund_started(self, refund):
        return self._send_refund(
            "refund.started",
            refund,
            f"Your refund of ₹{refund.amount} is on its way",
            f"We started a refund of ₹{refund.amount} for order {refund.payment.order.order_number}. "
            "We'll email you when it is complete.",
        )

    def send_refund_completed(self, refund):
        return self._send_refund(
            "refund.completed",
            refund,
            f"Your refund of ₹{refund.amount} is complete",
            f"We refunded ₹{refund.amount} for order {refund.payment.order.order_number} "
            "to your original payment method. Your bank may take a few days to show it.",
        )

    def send_payment_alert(self, admin, payment, summary):
        return self._send_message(
            "payment.admin_alert",
            admin,
            f"Payment {payment.reference} needs attention",
            [summary],
            frontend_link(f"/admin/payments/{payment.id}"),
            "Review payment",
        )

    def _send_refund(self, event_type, refund, subject, paragraph):
        return self._send_message(
            event_type,
            refund.payment.customer,
            subject,
            [paragraph],
            frontend_link(f"/my-orders/{refund.payment.order_id}"),
            "View my order",
            reason=refund.reason,
        )
