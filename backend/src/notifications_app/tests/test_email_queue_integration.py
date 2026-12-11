from django.core import mail

from src.cart_app.tests.helpers import put_in_cart
from src.notifications_app.models import EmailOutbox
from src.notifications_app.services.email_notifications import (
    PASSWORD_RESET_SUBJECT,
    SHOP_APPROVED_SUBJECT,
    WELCOME_SUBJECT,
)
from src.notifications_app.tests.queue_helpers import EmailQueueTestMixin
from src.orders_app.tests.helpers import ORDERS_URL, OrderApiTestCase
from src.payments_app.tests.helpers import PaymentApiTestCase, payment_entity
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import ShopApiTestCase, admin_url, create_shop
from src.users_app.tests.helpers import ApiTestCase, create_user
from src.users_app.tests.test_passwords import FORGOT_PASSWORD_URL
from src.users_app.tests.test_registration import CUSTOMER_URL, registration_payload


class QueuedEmailAssertions:

    def assert_queued_only(self, *event_types):
        self.assertEqual(sorted(EmailOutbox.objects.values_list("event_type", flat=True)), sorted(event_types))
        self.assertEqual(mail.outbox, [], "Emails must not be sent during the request when the queue is on.")

    def deliver(self):
        self.run_worker()
        self.assertFalse(EmailOutbox.objects.exclude(status=EmailOutbox.Status.SENT).exists())


class QueuedRegistrationEmailTests(QueuedEmailAssertions, EmailQueueTestMixin, ApiTestCase):

    def test_registration_welcome_email_goes_through_queue(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(CUSTOMER_URL, registration_payload(), format="json")

        self.assertEqual(response.status_code, 201)
        self.assert_queued_only("user.welcome")
        self.deliver()
        self.assertEqual([(m.to, m.subject) for m in mail.outbox], [(["asha@example.com"], WELCOME_SUBJECT)])

    def test_password_reset_email_goes_through_queue_and_token_is_not_kept(self):
        user = create_user("kiran@example.com")

        self.client.post(FORGOT_PASSWORD_URL, {"email": user.email}, format="json")

        self.assert_queued_only("user.password_reset")
        self.deliver()
        self.assertEqual(mail.outbox[0].subject, PASSWORD_RESET_SUBJECT)
        self.assertIn("token=", mail.outbox[0].alternatives[0].content)
        outbox = EmailOutbox.objects.get()
        self.assertEqual((outbox.html, outbox.text), ("", ""))


class QueuedShopEmailTests(QueuedEmailAssertions, EmailQueueTestMixin, ShopApiTestCase):

    def test_shop_approval_email_goes_through_queue(self):
        shop = create_shop(self.seller, Shop.ApprovalStatus.PENDING)
        self.authenticate(self.admin)

        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(admin_url(shop.id, "approve"), {}, format="json")

        self.assert_queued_only("shop.approved")
        self.deliver()
        self.assertEqual(mail.outbox[0].subject, SHOP_APPROVED_SUBJECT)
        self.assertEqual(mail.outbox[0].to, [self.seller.email])


class QueuedOrderEmailTests(QueuedEmailAssertions, EmailQueueTestMixin, OrderApiTestCase):

    def test_order_confirmation_emails_go_through_queue(self):
        put_in_cart(self.customer, self.saree, 1)
        put_in_cart(self.customer, self.dupatta, 1)
        self.authenticate(self.customer)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(ORDERS_URL, {"address_id": self.address.id}, format="json")

        self.assertEqual(response.status_code, 201)
        self.assert_queued_only("order.placed", "order.new_for_seller", "order.new_for_seller")
        self.deliver()
        self.assertEqual(len(mail.outbox), 3)


class QueuedPaymentEmailTests(QueuedEmailAssertions, EmailQueueTestMixin, PaymentApiTestCase):

    def test_payment_received_email_goes_through_queue_once(self):
        payment = self.pending_payment()
        entity = payment_entity(payment)

        for event_id in ("evt_1", "evt_1", "evt_2"):
            with self.captureOnCommitCallbacks(execute=True):
                self.send_webhook("payment.captured", "payment", entity, event_id=event_id)

        self.assert_queued_only("payment.received")
        self.deliver()
        self.assertEqual(mail.outbox[0].subject, f"Payment received for order {self.order.order_number}")
