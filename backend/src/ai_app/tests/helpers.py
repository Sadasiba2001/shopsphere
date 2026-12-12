import json
from unittest import mock

from django.test import override_settings
from django.urls import reverse

from src.ai_app.services.chat_provider import ChatCompletion
from src.ai_app.services.prompts import (
    RECOMMENDATION_PROMPT,
    REVIEW_SUMMARY_PROMPT,
    SEARCH_INTENT_PROMPT,
    SHOPPING_ASSISTANT_PROMPT,
)
from src.orders_app.tests.helpers import OrderApiTestCase

ASSISTANT_URL = reverse("ai:shopping-assistant")
SEARCH_URL = reverse("ai:product-search")
RECOMMENDATIONS_URL = reverse("ai:recommendations")

AI_SETTINGS = {
    "AI_ENABLED": True,
    "NVIDIA_API_KEY": "test-key",
    "NVIDIA_API_URL": "https://ai.example.invalid/v1/chat/completions",
    "NVIDIA_MODEL": "test-model",
}


def review_summary_url(slug):
    return reverse("ai:review-summary", args=[slug])


def default_answers(product_ids):
    return {
        SEARCH_INTENT_PROMPT: {
            "keywords": ["saree"],
            "category_id": None,
            "brand": None,
            "min_price": None,
            "max_price": None,
            "in_stock_only": False,
            "sort": "relevance",
        },
        SHOPPING_ASSISTANT_PROMPT: {"reply": "This saree is a good pick.", "recommended_product_ids": product_ids},
        REVIEW_SUMMARY_PROMPT: {
            "sentiment": "positive",
            "positives": ["Soft fabric"],
            "negatives": [],
            "characteristics": ["Lightweight"],
            "summary": "Shoppers like the fabric.",
        },
        RECOMMENDATION_PROMPT: {"explanation": "These are popular picks."},
    }


class FakeChatProvider:

    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def complete(self, messages, temperature, max_tokens):
        self.calls.append(messages)
        return ChatCompletion(content=json.dumps(self.answers[messages[0]["content"]]), finish_reason="stop")

    def system_prompts(self):
        return [messages[0]["content"] for messages in self.calls]

    def contexts(self):
        return [json.loads(messages[1]["content"]) for messages in self.calls]

    def sent_text(self):
        return " ".join(message["content"] for messages in self.calls for message in messages)


class AiApiTestCase(OrderApiTestCase):

    def setUp(self):
        super().setUp()
        settings_override = override_settings(**AI_SETTINGS)
        settings_override.enable()
        self.addCleanup(settings_override.disable)
        self.provider = FakeChatProvider(default_answers([self.saree.id]))
        provider_patch = mock.patch(
            "src.ai_app.services.chat_provider.OpenAICompatibleChatProvider",
            return_value=self.provider,
        )
        provider_patch.start()
        self.addCleanup(provider_patch.stop)
        self.sign_out()

    def sign_out(self):
        self.client.credentials()

    def ask(self, message="Show me a saree", **extra):
        return self.client.post(ASSISTANT_URL, {"message": message}, format="json", **extra)

    def search(self, query="saree", **extra):
        return self.client.post(SEARCH_URL, {"query": query}, format="json", **extra)
