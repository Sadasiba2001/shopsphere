import hashlib
from dataclasses import asdict, dataclass, field
from decimal import Decimal

from django.core.cache import cache

from src.ai_app.serializers.ai_output_serializers import MAX_KEYWORDS, SearchIntentOutputSerializer
from src.ai_app.services.ai_service import AiService
from src.ai_app.services.prompts import SEARCH_INTENT_PROMPT
from src.products_app.repositories.category_repository import CategoryRepository
from src.products_app.repositories.product_repository import ProductRepository

CACHE_SECONDS = 3600
CATEGORY_LIMIT = 300
RELEVANCE = "relevance"
SORT_ORDERINGS = {"price_low": "price", "price_high": "-price", "newest": "newest"}


@dataclass(frozen=True)
class SearchIntent:
    keywords: tuple = field(default_factory=tuple)
    category_id: int | None = None
    category_name: str | None = None
    brand: str | None = None
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    in_stock_only: bool = False
    sort: str = RELEVANCE

    def filters(self, include_keywords=True):
        return {
            "keywords": list(self.keywords) if include_keywords else [],
            "category": self.category_id,
            "brand": self.brand,
            "min_price": self.min_price,
            "max_price": self.max_price,
            "in_stock": True if self.in_stock_only else None,
            "ordering": SORT_ORDERINGS.get(self.sort),
        }

    def describe(self):
        data = asdict(self)
        data["keywords"] = list(self.keywords)
        return data


class SearchIntentService:

    def __init__(self, ai_service=None, category_repository=CategoryRepository, product_repository=ProductRepository):
        self._ai_service = ai_service or AiService()
        self._category_repository = category_repository
        self._product_repository = product_repository

    def parse(self, query):
        normalized = " ".join(query.lower().split())
        categories = self._categories()
        cache_key = self._cache_key(normalized, categories)
        cached = cache.get(cache_key)
        if cached is not None:
            return SearchIntent(**cached)
        context = {
            "request": normalized,
            "categories": [{"id": category_id, "name": name} for category_id, name in categories.items()],
        }
        data = self._ai_service.generate_json(SEARCH_INTENT_PROMPT, context, SearchIntentOutputSerializer, 300)
        intent = self._verified(data, categories)
        cache.set(cache_key, {**asdict(intent), "keywords": intent.keywords}, CACHE_SECONDS)
        return intent

    @staticmethod
    def _cache_key(normalized, categories):
        category_fingerprint = sorted(categories.items())
        digest = hashlib.sha256(f"{normalized}|{category_fingerprint}".encode()).hexdigest()
        return f"ai:search-intent:{digest}"

    def _categories(self):
        visible = self._category_repository.list_visible()[:CATEGORY_LIMIT]
        return {category.id: category.path_label for category in visible}

    def _verified(self, data, categories):
        keywords = self._keywords(data["keywords"])
        brand = (data.get("brand") or "").strip() or None
        if brand and not self._product_repository.list_visible({"brand": brand}).exists():
            keywords = self._keywords([*keywords, brand])
            brand = None
        category_id = data.get("category_id") if data.get("category_id") in categories else None
        min_price, max_price = data.get("min_price"), data.get("max_price")
        if min_price is not None and max_price is not None and min_price > max_price:
            min_price, max_price = max_price, min_price
        return SearchIntent(
            keywords=keywords,
            category_id=category_id,
            category_name=categories.get(category_id),
            brand=brand,
            min_price=min_price or None,
            max_price=max_price,
            in_stock_only=data["in_stock_only"],
            sort=data["sort"],
        )

    @staticmethod
    def _keywords(words):
        unique = []
        for word in words:
            cleaned = " ".join(word.lower().split())
            if cleaned and cleaned not in unique:
                unique.append(cleaned)
        return tuple(unique[:MAX_KEYWORDS])
