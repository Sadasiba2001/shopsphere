from dataclasses import dataclass

from src.ai_app.serializers.ai_output_serializers import AssistantReplyOutputSerializer
from src.ai_app.services.ai_product_search_service import AiProductSearchService
from src.ai_app.services.ai_service import AiService, ensure_ai_available
from src.ai_app.services.product_context import product_facts
from src.ai_app.services.prompts import SHOPPING_ASSISTANT_PROMPT
from src.ai_app.services.search_intent_service import SearchIntentService
from src.ai_app.services.text_safety import drop_sentences_with_unknown_prices, mentioned_prices
from src.products_app.repositories.product_repository import ProductRepository

CANDIDATE_LIMIT = 8
RECOMMENDATION_LIMIT = 5
PRICE_FIELDS = ("price", "discount_price", "effective_price")
FALLBACK_REPLY = "Here are the products that best match your request."
NO_MATCH_REPLY = "I couldn't find products that match your request. Try different words or a wider price range."


@dataclass(frozen=True)
class AssistantAnswer:
    reply: str
    search: dict
    broadened: bool
    recommended_product_ids: list
    products: list


class ShoppingAssistantService:

    def __init__(self, ai_service=None, search_service=None, product_repository=ProductRepository):
        self._ai_service = ai_service or AiService()
        self._search_service = search_service or AiProductSearchService(SearchIntentService(self._ai_service))
        self._product_repository = product_repository

    def ask(self, message, product_ids=()):
        ensure_ai_available()
        referenced = self._referenced(product_ids)
        result = self._search_service.search(message)
        candidates = self._unique([*referenced, *result.products[:CANDIDATE_LIMIT]])
        facts = [product_facts(product) for product in candidates]
        context = {
            "shopper_message": message,
            "interpreted_search": result.intent.describe(),
            "products": facts,
        }
        answer = self._ai_service.generate_json(
            SHOPPING_ASSISTANT_PROMPT,
            context,
            AssistantReplyOutputSerializer,
            600,
            creative=True,
        )
        recommended = self._verified_ids(answer["recommended_product_ids"], candidates)
        ranked = sorted(candidates, key=lambda product: self._rank(product.id, recommended))
        return AssistantAnswer(
            reply=self._grounded_reply(answer["reply"], facts, result.intent, message),
            search=result.intent.describe(),
            broadened=result.broadened,
            recommended_product_ids=recommended,
            products=ranked,
        )

    @staticmethod
    def _grounded_reply(reply, facts, intent, message):
        known = {fact[field] for fact in facts for field in PRICE_FIELDS if fact.get(field) is not None}
        known |= {price for price in (intent.min_price, intent.max_price) if price is not None}
        known |= mentioned_prices(message)
        grounded = drop_sentences_with_unknown_prices(reply, known)
        if grounded:
            return grounded
        return FALLBACK_REPLY if facts else NO_MATCH_REPLY

    def _referenced(self, product_ids):
        products = (self._product_repository.get_visible_by_id(product_id) for product_id in product_ids)
        return [product for product in products if product is not None]

    @staticmethod
    def _unique(products):
        unique = {}
        for product in products:
            unique.setdefault(product.id, product)
        return list(unique.values())

    @staticmethod
    def _verified_ids(product_ids, candidates):
        known = {product.id for product in candidates}
        return [product_id for product_id in dict.fromkeys(product_ids) if product_id in known][:RECOMMENDATION_LIMIT]

    @staticmethod
    def _rank(product_id, recommended):
        return recommended.index(product_id) if product_id in recommended else len(recommended)
