from decimal import ROUND_HALF_UP, Decimal

from src.products_app.services.product_stock import options_of, product_quantity

SUMMARY_LIMIT = 300
OPTION_LIMIT = 10


def _money(value):
    return None if value is None else str(value)


def _discount_percent(product):
    if product.discount_price is None:
        return 0
    saving = (product.price - product.discount_price) / product.price * 100
    return int(Decimal(saving).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def product_facts(product):
    summary = product.short_description or product.description
    rating = getattr(product, "average_rating", None)
    return {
        "id": product.id,
        "name": product.name,
        "brand": product.brand or None,
        "category": product.category.path_label if product.category else None,
        "price": _money(product.price),
        "discount_price": _money(product.discount_price),
        "effective_price": _money(product.discount_price or product.price),
        "discount_percent": _discount_percent(product),
        "in_stock": product_quantity(product) > 0,
        "options": [variant.label for variant in options_of(product) if variant.is_active][:OPTION_LIMIT],
        "average_rating": None if rating is None else round(float(rating), 1),
        "review_count": getattr(product, "review_count", 0),
        "summary": summary[:SUMMARY_LIMIT],
    }
