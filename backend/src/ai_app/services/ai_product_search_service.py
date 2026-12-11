from dataclasses import dataclass

from src.ai_app.repositories.product_ranking_repository import ProductRankingRepository
from src.ai_app.services.ai_service import ensure_ai_available
from src.ai_app.services.search_intent_service import RELEVANCE, SearchIntent, SearchIntentService
from src.products_app.services.catalog_service import CatalogService


@dataclass(frozen=True)
class AiSearchResult:
    intent: SearchIntent
    products: object
    broadened: bool


class AiProductSearchService:

    def __init__(self, intent_service=None, catalog_service=None, ranking_repository=ProductRankingRepository):
        self._intent_service = intent_service or SearchIntentService()
        self._catalog_service = catalog_service or CatalogService()
        self._ranking_repository = ranking_repository

    def search(self, query):
        ensure_ai_available()
        intent = self._intent_service.parse(query)
        products = self._find(intent, include_keywords=True)
        broadened = False
        if intent.keywords and (intent.category_id or intent.brand) and not products.exists():
            products = self._find(intent, include_keywords=False)
            broadened = True
        return AiSearchResult(intent=intent, products=products, broadened=broadened)

    def _find(self, intent, include_keywords):
        products = self._catalog_service.list_products(intent.filters(include_keywords))
        if include_keywords and intent.keywords and intent.sort == RELEVANCE:
            return self._ranking_repository.by_keywords(products, intent.keywords)
        return products
