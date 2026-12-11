from django.db import IntegrityError, transaction

from src.orders_app.repositories.order_repository import OrderRepository
from src.reviews_app.exceptions import ProductNotPurchased, ReviewAlreadyExists, ReviewNotFound
from src.reviews_app.repositories.review_repository import ReviewRepository


class CustomerReviewService:

    def __init__(self, review_repository=ReviewRepository, order_repository=OrderRepository):
        self._review_repository = review_repository
        self._order_repository = order_repository

    def list_my_reviews(self, customer):
        return self._review_repository.list_for_customer(customer.id)

    def get_status_for_product(self, customer, product_id):
        review = self._review_repository.get_for_product(customer.id, product_id)
        can_review = review is None and self._order_repository.has_received_product(customer.id, product_id)
        return {"can_review": can_review, "review": review}

    def create_review(self, customer, product_id, rating, title="", comment=""):
        if not self._order_repository.has_received_product(customer.id, product_id):
            raise ProductNotPurchased()
        content = {"rating": rating, "title": title, "comment": comment}
        previous = self._review_repository.find_including_deleted(customer.id, product_id)
        if previous is not None:
            if not self._review_repository.restore_if_deleted(previous.id, **content):
                raise ReviewAlreadyExists()
            return self.get_my_review(customer, previous.id)
        try:
            with transaction.atomic():
                review = self._review_repository.create(customer=customer, product_id=product_id, **content)
        except IntegrityError as error:
            raise ReviewAlreadyExists() from error
        return self.get_my_review(customer, review.id)

    def get_my_review(self, customer, review_id):
        review = self._review_repository.get_for_customer(review_id, customer.id)
        if review is None:
            raise ReviewNotFound()
        return review

    def update_review(self, customer, review_id, changes):
        return self._review_repository.update_fields(self.get_my_review(customer, review_id), changes)

    def delete_review(self, customer, review_id):
        self._review_repository.mark_deleted(self.get_my_review(customer, review_id).id)
