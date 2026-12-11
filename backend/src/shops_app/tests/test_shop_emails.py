from smtplib import SMTPException
from unittest import mock

from django.core import mail
from django.test import override_settings
from rest_framework import status

from src.notifications_app.services.email_notifications import (
    SHOP_APPROVED_SUBJECT,
    SHOP_REACTIVATED_SUBJECT,
    SHOP_REJECTED_SUBJECT,
    SHOP_SUSPENDED_SUBJECT,
)
from src.shops_app.models import Shop
from src.shops_app.tests.helpers import ShopApiTestCase, admin_url, create_shop

DJANGO_SEND = "src.notifications_app.services.email_senders.EmailMultiAlternatives.send"
SEND_APPROVED = "src.notifications_app.services.email_notifications.EmailNotifications.send_shop_approved"
REJECTION_REASON = "GST certificate is unreadable."


@override_settings(APP_ENV="DEV")
class ShopReviewEmailTests(ShopApiTestCase):

    def setUp(self):
        super().setUp()
        self.shop = create_shop(self.seller, Shop.ApprovalStatus.PENDING)
        self.authenticate(self.admin)

    def review(self, action, data=None):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(admin_url(self.shop.id, action), data or {}, format="json")

    def reject(self):
        return self.review("reject", {"reason": REJECTION_REASON})

    def assert_status(self, approval_status):
        self.shop.refresh_from_db()
        self.assertEqual(self.shop.approval_status, approval_status)

    def test_approval_emails_shop_owner(self):
        response = self.review("approve")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.seller.email])
        self.assertEqual(mail.outbox[0].subject, SHOP_APPROVED_SUBJECT)
        self.assertIn(self.shop.name, mail.outbox[0].alternatives[0].content)

    def test_rejection_emails_shop_owner_with_reason(self):
        response = self.reject()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.seller.email])
        self.assertEqual(mail.outbox[0].subject, SHOP_REJECTED_SUBJECT)
        self.assertIn(REJECTION_REASON, mail.outbox[0].alternatives[0].content)

    def test_email_waits_for_commit(self):
        with self.captureOnCommitCallbacks() as callbacks:
            self.client.post(admin_url(self.shop.id, "approve"))

        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(len(callbacks), 1)

    def test_repeated_approval_sends_one_email(self):
        self.review("approve")
        repeated = self.review("approve")

        self.assertNotEqual(repeated.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)

    def test_repeated_rejection_sends_one_email(self):
        self.reject()
        repeated = self.reject()

        self.assertNotEqual(repeated.status_code, status.HTTP_200_OK)
        self.assertEqual(len(mail.outbox), 1)

    def test_suspension_and_reactivation_email_the_owner_once(self):
        self.review("approve")
        mail.outbox.clear()

        self.review("suspend", {"reason": "Policy review."})
        self.review("suspend", {"reason": "Policy review."})

        self.assertEqual([message.subject for message in mail.outbox], [SHOP_SUSPENDED_SUBJECT])
        self.assertEqual(mail.outbox[0].to, [self.seller.email])
        self.assertIn("Policy review.", mail.outbox[0].body)

        self.review("reactivate")

        self.assertEqual(mail.outbox[-1].subject, SHOP_REACTIVATED_SUBJECT)
        self.assertEqual(len(mail.outbox), 2)

    def test_delivery_failure_does_not_break_approval(self):
        with mock.patch(DJANGO_SEND, side_effect=SMTPException), \
                self.assertLogs("src.notifications_app.services.email_service", "ERROR"):
            response = self.review("approve")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assert_status(Shop.ApprovalStatus.APPROVED)

    def test_delivery_failure_does_not_break_rejection(self):
        with mock.patch(DJANGO_SEND, side_effect=SMTPException), \
                self.assertLogs("src.notifications_app.services.email_service", "ERROR"):
            response = self.reject()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assert_status(Shop.ApprovalStatus.REJECTED)

    def test_unexpected_notification_error_does_not_break_approval(self):
        with mock.patch(SEND_APPROVED, side_effect=RuntimeError), self.assertLogs("django.test", "ERROR"):
            response = self.review("approve")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assert_status(Shop.ApprovalStatus.APPROVED)
