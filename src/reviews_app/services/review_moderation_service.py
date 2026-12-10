from django.db import transaction

from src.reviews_app.exceptions import ReviewNotFound, ReviewStatusUnchanged
from src.reviews_app.repositories.review_repository import ReviewRepository


class ReviewModerationService:

    def __init__(self, review_repository=ReviewRepository):
        self._review_repository = review_repository

    def list_reviews(self, filters):
        return self._review_repository.list_all(filters)

    def get_review(self, review_id):
        review = self._review_repository.get_by_id(review_id)
        if review is None:
            raise ReviewNotFound()
        return review

    def set_active(self, admin, review_id, is_active, reason=""):
        review = self.get_review(review_id)
        with transaction.atomic():
            if not self._review_repository.set_active_if_changed(review.id, is_active):
                raise ReviewStatusUnchanged(is_active)
            self._review_repository.add_moderation(
                review=review,
                is_active=is_active,
                reason=reason,
                moderated_by=admin,
            )
        return self.get_review(review_id)
