from django.core.cache import cache

from src.ai_app.repositories.review_insight_repository import ReviewInsightRepository
from src.ai_app.serializers.ai_output_serializers import ReviewSummaryOutputSerializer
from src.ai_app.services.ai_service import AiService, ensure_ai_available
from src.ai_app.services.prompts import REVIEW_SUMMARY_PROMPT
from src.ai_app.services.text_safety import mask_contact_details
from src.products_app.services.catalog_service import CatalogService
from src.reviews_app.models import MAX_RATING, MIN_RATING
from src.reviews_app.repositories.review_repository import ReviewRepository

MIN_REVIEWS_FOR_SUMMARY = 3
MAX_REVIEWS_SENT = 40
REVIEW_TEXT_LIMIT = 400
TOTAL_TEXT_LIMIT = 10000
CACHE_SECONDS = 6 * 3600
NO_REVIEWS_NOTICE = "This product has no reviews yet."
TOO_FEW_REVIEWS_NOTICE = "There are too few reviews to form a reliable summary."
AI_NOTICE = "This summary was written by AI from customer reviews. Read the reviews for full details."


def rounded_rating(average):
    return None if average is None else round(float(average), 1)


class ReviewSummaryService:

    def __init__(
        self,
        ai_service=None,
        catalog_service=None,
        review_repository=ReviewRepository,
        insight_repository=ReviewInsightRepository,
    ):
        self._ai_service = ai_service or AiService()
        self._catalog_service = catalog_service or CatalogService()
        self._review_repository = review_repository
        self._insight_repository = insight_repository

    def summarize(self, product_slug):
        ensure_ai_available()
        product = self._catalog_service.get_product(product_slug)
        reviews = self._review_repository.list_visible_for_product(product.id)
        stats = self._insight_repository.stats(reviews)
        result = self._base_result(product, stats)
        if stats["count"] < MIN_REVIEWS_FOR_SUMMARY:
            result["notice"] = NO_REVIEWS_NOTICE if stats["count"] == 0 else TOO_FEW_REVIEWS_NOTICE
            return result
        cache_key = f"ai:review-summary:{product.id}:{stats['count']}:{stats['last_change'].timestamp()}"
        summary = cache.get(cache_key)
        if summary is None:
            summary = self._generate(product, stats, reviews)
            cache.set(cache_key, summary, CACHE_SECONDS)
        return {**result, "reliable": True, "summary": summary, "notice": AI_NOTICE}

    def _generate(self, product, stats, reviews):
        context = {
            "product": product.name,
            "review_count": stats["count"],
            "average_rating": rounded_rating(stats["average"]),
            "reviews": self._review_texts(reviews),
        }
        return self._ai_service.generate_json(REVIEW_SUMMARY_PROMPT, context, ReviewSummaryOutputSerializer, 600)

    def _review_texts(self, reviews):
        texts, budget = [], TOTAL_TEXT_LIMIT
        for review in self._insight_repository.recent_texts(reviews, MAX_REVIEWS_SENT):
            text = mask_contact_details(" ".join(part for part in (review["title"], review["comment"]) if part))
            text = text[:REVIEW_TEXT_LIMIT]
            if len(text) > budget:
                break
            budget -= len(text)
            texts.append({"rating": review["rating"], "text": text})
        return texts

    @staticmethod
    def _base_result(product, stats):
        return {
            "product": {"id": product.id, "name": product.name, "slug": product.slug},
            "review_count": stats["count"],
            "average_rating": rounded_rating(stats["average"]),
            "rating_distribution": {
                str(rating): stats["distribution"].get(rating, 0) for rating in range(MIN_RATING, MAX_RATING + 1)
            },
            "reliable": False,
            "summary": None,
        }
