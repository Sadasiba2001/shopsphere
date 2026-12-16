from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from src.common.catalog_cache import cached_catalog_data
from src.common.responses import success_response
from src.products_app.serializers.home_catalog_serializer import HomeCatalogSerializer
from src.products_app.services.home_catalog_service import HomeCatalogService


class HomeCatalogController(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        data = cached_catalog_data(
            "home",
            request,
            lambda: HomeCatalogSerializer(HomeCatalogService().get_home_catalog(), context={"request": request}).data,
        )
        return success_response("Home catalog retrieved successfully.", data)
