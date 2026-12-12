from unittest import mock

from django.contrib.auth.models import AnonymousUser
from rest_framework.throttling import SimpleRateThrottle

from src.ai_app.services.prompts import SHOPPING_ASSISTANT_PROMPT
from src.ai_app.tests.helpers import AiApiTestCase
from src.ai_app.throttling import quota_throttles


def rates(**overrides):
    return mock.patch.dict(SimpleRateThrottle.THROTTLE_RATES, overrides)


class QuotaScopeTests(AiApiTestCase):

    def test_guests_use_guest_scopes(self):
        scopes = [throttle.scope for throttle in quota_throttles(AnonymousUser(), "ai_assistant")]

        self.assertEqual(scopes, ["ai_assistant", "ai_guest_daily", "ai_guest_total"])

    def test_signed_in_users_use_the_user_daily_scope(self):
        scopes = [throttle.scope for throttle in quota_throttles(self.customer, "ai_assistant")]

        self.assertEqual(scopes, ["ai_assistant", "ai_daily"])

    def test_guest_rates_have_defaults(self):
        self.assertEqual(SimpleRateThrottle.THROTTLE_RATES["ai_guest_daily"], "30/day")
        self.assertEqual(SimpleRateThrottle.THROTTLE_RATES["ai_guest_total"], "1000/day")


class GuestRateLimitTests(AiApiTestCase):

    def test_guest_daily_limit_blocks_further_model_calls(self):
        with rates(ai_guest_daily="2/day"):
            statuses = [self.ask(f"saree number {index}").status_code for index in range(3)]

        self.assertEqual(statuses, [200, 200, 429])
        self.assertEqual(self.provider.system_prompts().count(SHOPPING_ASSISTANT_PROMPT), 2)

    def test_guest_daily_limit_is_per_ip(self):
        with rates(ai_guest_daily="1/day"):
            first = self.ask("saree one", REMOTE_ADDR="203.0.113.1")
            blocked = self.ask("saree two", REMOTE_ADDR="203.0.113.1")
            other_ip = self.ask("saree three", REMOTE_ADDR="203.0.113.2")

        self.assertEqual((first.status_code, blocked.status_code, other_ip.status_code), (200, 429, 200))

    def test_total_guest_limit_caps_all_ips_together(self):
        with rates(ai_guest_total="2/day"):
            statuses = [
                self.ask(f"saree {index}", REMOTE_ADDR=f"203.0.113.{index + 1}").status_code for index in range(3)
            ]

        self.assertEqual(statuses, [200, 200, 429])

    def test_blocked_request_does_not_call_the_model(self):
        with rates(ai_guest_daily="1/day"):
            self.ask("saree one")
            calls_before = len(self.provider.calls)
            self.ask("saree two")

        self.assertEqual(len(self.provider.calls), calls_before)

    def test_feature_limit_still_applies_to_guests(self):
        with rates(ai_search="1/hour"):
            statuses = [self.search(f"saree {index}").status_code for index in range(2)]

        self.assertEqual(statuses, [200, 429])


class CustomerRateLimitTests(AiApiTestCase):

    def setUp(self):
        super().setUp()
        self.authenticate(self.customer)

    def test_guest_limits_do_not_apply_to_customers(self):
        with rates(ai_guest_daily="1/day", ai_guest_total="1/day"):
            statuses = [self.ask(f"saree {index}").status_code for index in range(2)]

        self.assertEqual(statuses, [200, 200])

    def test_customer_daily_limit_applies(self):
        with rates(ai_daily="1/day"):
            statuses = [self.ask(f"saree {index}").status_code for index in range(2)]

        self.assertEqual(statuses, [200, 429])

    def test_customers_on_the_same_ip_have_separate_limits(self):
        with rates(ai_daily="1/day"):
            first = self.ask("saree one")
            self.authenticate(self.other_customer)
            second = self.ask("saree two")

        self.assertEqual((first.status_code, second.status_code), (200, 200))
