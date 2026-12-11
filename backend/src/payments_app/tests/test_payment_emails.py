from django.core import mail
from django.urls import reverse
from razorpay.errors import BadRequestError

from src.payments_app.models import Refund
from src.payments_app.tests.helpers import PaymentApiTestCase, payment_entity, refund_entity


class PaymentEmailTests(PaymentApiTestCase):

    def subjects_to(self, user):
        return [message.subject for message in mail.outbox if message.to == [user.email]]

    def webhook(self, *args, **options):
        with self.captureOnCommitCallbacks(execute=True):
            return self.send_webhook(*args, **options)

    def cancel_order(self):
        self.authenticate(self.customer)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("customer-orders:cancel", args=[self.order.id]), {}, format="json")

    def test_payment_success_is_emailed_once_for_duplicate_webhooks(self):
        payment = self.pending_payment()
        entity = payment_entity(payment)

        self.webhook("payment.captured", "payment", entity, event_id="evt_1")
        self.webhook("payment.captured", "payment", entity, event_id="evt_1")
        self.webhook("payment.captured", "payment", entity, event_id="evt_2")

        self.assertEqual(self.subjects_to(self.customer), [f"Payment received for order {self.order.order_number}"])
        body = mail.outbox[0].body
        for private_value in ("pay_test001", "buyer@upi", payment.razorpay_order_id):
            self.assertNotIn(private_value, body)

    def test_payment_failure_is_emailed_once_per_payment(self):
        payment = self.pending_payment()

        for attempt in ("pay_1", "pay_2"):
            entity = payment_entity(payment, attempt, status="failed", error_description="Card declined")
            self.webhook("payment.failed", "payment", entity, event_id=f"evt_{attempt}")

        self.assertEqual(self.subjects_to(self.customer), [f"Payment failed for order {self.order.order_number}"])

    def test_rejected_webhook_sends_nothing(self):
        payment = self.pending_payment()

        self.webhook("payment.captured", "payment", payment_entity(payment, amount=1))

        self.assertEqual(mail.outbox, [])

    def test_refund_progress_is_emailed_to_the_customer(self):
        payment = self.paid_payment()
        self.razorpay.payment.refund.side_effect = None
        self.razorpay.payment.refund.return_value = {"id": "rfnd_1", "status": "pending"}
        with self.captureOnCommitCallbacks(execute=True):
            self.refund(payment, "100.00")
        self.assertEqual(self.subjects_to(self.customer), ["Your refund of ₹100.00 is on its way"])

        refund = Refund.objects.get()
        for event_id in ("evt_1", "evt_2"):
            self.webhook("refund.processed", "refund", refund_entity(refund, "rfnd_1"), event_id=event_id)

        self.assertEqual(self.subjects_to(self.customer)[1:], ["Your refund of ₹100.00 is complete"])
        self.assertEqual(self.subjects_to(self.admin), [])

    def test_failed_cancellation_refund_alerts_admins_once(self):
        payment = self.paid_payment()
        self.razorpay.payment.refund.side_effect = BadRequestError("Insufficient balance.")

        with self.assertLogs("src.payments_app", "WARNING"):
            self.cancel_order()

        self.assertEqual(self.subjects_to(self.admin), [f"Payment {payment.reference} needs attention"])
        self.assertNotIn("Insufficient balance", mail.outbox[-1].body)

    def test_second_payment_for_a_paid_order_alerts_admins(self):
        first = self.pending_payment()
        self.webhook("payment.failed", "payment", payment_entity(first, "pay_1", status="failed"), event_id="evt_1")
        self.paid_payment(payment_id="pay_2")
        mail.outbox.clear()

        self.webhook("payment.captured", "payment", payment_entity(first, "pay_1"), event_id="evt_3")

        self.assertEqual(self.subjects_to(self.admin), [f"Payment {first.reference} needs attention"])
        self.assertEqual(self.subjects_to(self.customer), [])
