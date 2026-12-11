from collections import Counter
from dataclasses import dataclass
from datetime import timedelta

from django.core.cache import cache
from django.utils import timezone

from src.ai_app.repositories.product_ranking_repository import ProductRankingRepository
from src.ai_app.repositories.shopper_history_repository import ShopperHistoryRepository
from src.ai_app.serializers.ai_output_serializers import RecommendationExplanationOutputSerializer
from src.ai_app.services.ai_service import AiService
from src.ai_app.services.product_context import product_facts
from src.ai_app.services.prompts import RECOMMENDATION_PROMPT
from src.products_app.services.catalog_service import CatalogService
from src.users_app.models import User

POPULARITY_WINDOW_DAYS = 90
POPULAR_POOL_SIZE = 60
POPULAR_CACHE_SECONDS = 600
MAX_SIGNAL_CATEGORIES = 5
PERSONAL = "personal"
POPULAR = "popular"


@dataclass(frozen=True)
class Recommendations:
    basis: str
    signals: dict
    products: list
    explanation: str | None


class RecommendationService:

    def __init__(
        self,
        ai_service=None,
        catalog_service=None,
        history_repository=ShopperHistoryRepository,
        ranking_repository=ProductRankingRepository,
    ):
        self._ai_service = ai_service or AiService()
        self._catalog_service = catalog_service or CatalogService()
        self._history_repository = history_repository
        self._ranking_repository = ranking_repository

    def recommend(self, user, limit, explain):
        history = self._history(user)
        excluded = {row["product_id"] for row in history}
        categories = self._signal_categories(history)
        chosen = []
        for category_id in [*categories, None]:
            if len(chosen) >= limit:
                break
            pool = [product_id for product_id in self._popular_ids(category_id) if product_id not in excluded]
            picked = pool[:limit - len(chosen)]
            chosen += picked
            excluded.update(picked)
        products = self._load(chosen)
        basis = PERSONAL if categories else POPULAR
        signals = self._signals(basis, history)
        explanation = self._explain(signals, products) if explain and products else None
        return Recommendations(basis=basis, signals=signals, products=products, explanation=explanation)

    def _history(self, user):
        if not user.is_authenticated or user.role != User.Role.CUSTOMER:
            return []
        return [*self._history_repository.cart_products(user.id), *self._history_repository.purchased_products(user.id)]

    @staticmethod
    def _signal_categories(history):
        counts = Counter(
            row["product__category__parent_id"] or row["product__category_id"]
            for row in history
            if row["product__category_id"] is not None
        )
        return [category_id for category_id, _ in counts.most_common(MAX_SIGNAL_CATEGORIES)]

    def _popular_ids(self, category_id):
        cache_key = f"ai:popular-products:{category_id or 'all'}"
        product_ids = cache.get(cache_key)
        if product_ids is None:
            since = timezone.now() - timedelta(days=POPULARITY_WINDOW_DAYS)
            products = self._catalog_service.list_products({"in_stock": True, "category": category_id})
            product_ids = self._ranking_repository.popular_ids(products, since, POPULAR_POOL_SIZE)
            cache.set(cache_key, product_ids, POPULAR_CACHE_SECONDS)
        return product_ids

    def _load(self, product_ids):
        if not product_ids:
            return []
        products = self._catalog_service.list_products({"in_stock": True}).filter(pk__in=product_ids)
        position = {product_id: index for index, product_id in enumerate(product_ids)}
        return sorted(products, key=lambda product: position[product.id])

    @staticmethod
    def _signals(basis, history):
        if basis == POPULAR:
            return {"description": f"Best sellers from the last {POPULARITY_WINDOW_DAYS} days."}
        names = list(dict.fromkeys(
            row["product__category__name"] for row in history if row["product__category__name"]
        ))[:MAX_SIGNAL_CATEGORIES]
        return {"description": "Based on your cart and past orders.", "categories": names}

    def _explain(self, signals, products):
        context = {"signals": signals, "products": [product_facts(product) for product in products]}
        output = self._ai_service.generate_json(
            RECOMMENDATION_PROMPT,
            context,
            RecommendationExplanationOutputSerializer,
            250,
        )
        return output["explanation"]
