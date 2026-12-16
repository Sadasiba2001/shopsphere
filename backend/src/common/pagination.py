from rest_framework.pagination import PageNumberPagination

from src.common.responses import success_response


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def paginated_success_response(self, message, results, extra=None):
        return success_response(message, self.paginated_data(results, extra))

    def paginated_data(self, results, extra=None):
        return {
            **(extra or {}),
            "count": self.page.paginator.count,
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "results": results,
        }
