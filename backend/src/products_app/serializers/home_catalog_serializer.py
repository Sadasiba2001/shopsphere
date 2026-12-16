from rest_framework import serializers

from src.products_app.serializers.category_serializer import CategoryNodeSerializer
from src.products_app.serializers.product_serializer import ProductCardSerializer


class CategoryShelfSerializer(serializers.Serializer):
    category = CategoryNodeSerializer(read_only=True)
    products = ProductCardSerializer(many=True, read_only=True)


class HomeCatalogSerializer(serializers.Serializer):
    categories = CategoryNodeSerializer(many=True, read_only=True)
    new_arrivals = ProductCardSerializer(many=True, read_only=True)
    category_shelves = CategoryShelfSerializer(many=True, read_only=True)
