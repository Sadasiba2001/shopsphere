from django.core.exceptions import ObjectDoesNotExist

from src.products_app.option_choices import option_sort_key


def variant_quantity(variant):
    try:
        return variant.inventory.available_quantity
    except ObjectDoesNotExist:
        return 0


def product_quantity(product):
    return sum(variant_quantity(variant) for variant in product.variants.all() if variant.is_active)


def options_of(product):
    return sorted((variant for variant in product.variants.all() if not variant.is_default), key=option_sort_key)
