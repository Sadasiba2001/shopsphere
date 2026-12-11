from django.urls import path

from src.ai_app.controllers.admin_ai_controller import BusinessInsightsController
from src.ai_app.controllers.customer_ai_controller import (
    AiProductSearchController,
    RecommendationController,
    ReviewSummaryController,
    ShoppingAssistantController,
)
from src.ai_app.controllers.seller_ai_controller import ProductDescriptionController

app_name = "ai"

urlpatterns = [
    path("shopping-assistant/", ShoppingAssistantController.as_view(), name="shopping-assistant"),
    path("product-search/", AiProductSearchController.as_view(), name="product-search"),
    path("recommendations/", RecommendationController.as_view(), name="recommendations"),
    path("products/generate-description/", ProductDescriptionController.as_view(), name="generate-description"),
    path("products/<slug:slug>/review-summary/", ReviewSummaryController.as_view(), name="review-summary"),
    path("admin/business-insights/", BusinessInsightsController.as_view(), name="business-insights"),
]
