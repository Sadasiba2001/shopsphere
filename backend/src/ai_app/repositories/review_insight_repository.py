from django.db.models import Avg, Count, Max


class ReviewInsightRepository:

    @staticmethod
    def stats(reviews):
        totals = reviews.aggregate(count=Count("id"), average=Avg("rating"), last_change=Max("updated_at"))
        distribution = reviews.order_by().values("rating").annotate(count=Count("id"))
        totals["distribution"] = {row["rating"]: row["count"] for row in distribution}
        return totals

    @staticmethod
    def recent_texts(reviews, limit):
        return list(reviews.order_by("-created_at", "-id").values("rating", "title", "comment")[:limit])
