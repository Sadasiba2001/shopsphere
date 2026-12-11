from src.ai_app.serializers.ai_output_serializers import DescriptionOutputSerializer
from src.ai_app.services.ai_service import AiService, ensure_ai_available
from src.ai_app.services.prompts import DESCRIPTION_PROMPT
from src.products_app.exceptions import ProductNotFound
from src.products_app.repositories.category_repository import CategoryRepository
from src.products_app.repositories.product_repository import ProductRepository
from src.shops_app.services.shop_service import ShopService

EXISTING_TEXT_LIMIT = 1500


class ProductDescriptionService:

    def __init__(
        self,
        ai_service=None,
        shop_service=None,
        product_repository=ProductRepository,
        category_repository=CategoryRepository,
    ):
        self._ai_service = ai_service or AiService()
        self._shop_service = shop_service or ShopService()
        self._product_repository = product_repository
        self._category_repository = category_repository

    def generate(self, seller, data):
        ensure_ai_available()
        shop = self._shop_service.get_sellable_shop(seller)
        facts = self._product_facts(shop, data.get("product_id"))
        facts.update(self._seller_facts(data))
        context = {
            "facts": facts,
            "audience": data.get("audience") or None,
            "style": data["style"],
        }
        return self._ai_service.generate_json(
            DESCRIPTION_PROMPT,
            context,
            DescriptionOutputSerializer,
            900,
            creative=True,
        )

    def _product_facts(self, shop, product_id):
        if product_id is None:
            return {}
        product = self._product_repository.get_for_shop(product_id, shop.id)
        if product is None:
            raise ProductNotFound()
        return {
            "name": product.name,
            "brand": product.brand or None,
            "category": product.category.path_label if product.category else None,
            "existing_short_description": product.short_description or None,
            "existing_description": product.description[:EXISTING_TEXT_LIMIT] or None,
        }

    def _seller_facts(self, data):
        facts = {key: data[key] for key in ("name", "brand", "details") if data.get(key)}
        if data.get("specifications"):
            facts["specifications"] = data["specifications"]
        category_id = data.get("category")
        if category_id is not None:
            category = self._category_repository.get_by_id(category_id)
            if category is not None:
                facts["category"] = category.path_label
        return facts
