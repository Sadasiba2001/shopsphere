from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from src.ai_app.serializers.ai_request_serializers import (
    AiProductSearchRequestSerializer,
    RecommendationQuerySerializer,
    ShoppingAssistantRequestSerializer,
)
from src.ai_app.services.ai_product_search_service import AiProductSearchService
from src.ai_app.services.recommendation_service import RecommendationService
from src.ai_app.services.review_summary_service import ReviewSummaryService
from src.ai_app.services.search_intent_service import SearchIntentService
from src.ai_app.services.shopping_assistant_service import ShoppingAssistantService
from src.ai_app.throttling import request_ai_service
from src.common.controller_responses import validated_body, validated_query
from src.common.pagination import StandardPagination
from src.common.responses import success_response
from src.products_app.serializers.product_serializer import ProductSerializer
from src.users_app.permissions import IsGuestOrCustomer


def _products(request, products):
    return ProductSerializer(products, many=True, context={"request": request}).data


class ShoppingAssistantController(APIView):
    permission_classes = [IsGuestOrCustomer]
    throttle_classes = []

    def post(self, request):
        data = validated_body(ShoppingAssistantRequestSerializer, request)
        ai_service = request_ai_service(request, self, "ai_assistant")
        answer = ShoppingAssistantService(ai_service).ask(data["message"], data["product_ids"])
        return success_response(
            "Shopping assistant replied.",
            {
                "reply": answer.reply,
                "recommended_product_ids": answer.recommended_product_ids,
                "search": answer.search,
                "broadened": answer.broadened,
                "products": _products(request, answer.products),
            },
        )


class AiProductSearchController(APIView):
    permission_classes = [IsGuestOrCustomer]
    throttle_classes = []

    def post(self, request):
        data = validated_body(AiProductSearchRequestSerializer, request)
        ai_service = request_ai_service(request, self, "ai_search")
        result = AiProductSearchService(SearchIntentService(ai_service)).search(data["query"])
        paginator = StandardPagination()
        page = paginator.paginate_queryset(result.products, request, view=self)
        return paginator.paginated_success_response(
            "Products retrieved successfully.",
            _products(request, page),
            extra={"search": result.intent.describe(), "broadened": result.broadened},
        )


class RecommendationController(APIView):
    permission_classes = [AllowAny]
    throttle_classes = []

    def get(self, request):
        query = validated_query(RecommendationQuerySerializer, request)
        ai_service = request_ai_service(request, self, "ai_recommendation")
        recommendations = RecommendationService(ai_service).recommend(request.user, query["limit"], query["explain"])
        return success_response(
            "Recommendations retrieved successfully.",
            {
                "basis": recommendations.basis,
                "signals": recommendations.signals,
                "explanation": recommendations.explanation,
                "products": _products(request, recommendations.products),
            },
        )


class ReviewSummaryController(APIView):
    permission_classes = [AllowAny]
    throttle_classes = []

    def get(self, request, slug):
        ai_service = request_ai_service(request, self, "ai_review_summary")
        summary = ReviewSummaryService(ai_service).summarize(slug)
        return success_response("Review summary retrieved successfully.", {"review_summary": summary})
