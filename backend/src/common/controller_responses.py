from rest_framework import status

from src.common.pagination import StandardPagination
from src.common.responses import success_response


def validated_query(serializer_class, request):
    serializer = serializer_class(data=request.query_params)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def validated_body(serializer_class, request):
    serializer = serializer_class(data=request.data)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


def paginated_response(request, view, queryset, serializer_class, message):
    return success_response(message, paginated_data(request, view, queryset, serializer_class))


def paginated_data(request, view, queryset, serializer_class):
    paginator = StandardPagination()
    page = paginator.paginate_queryset(queryset, request, view=view)
    results = serializer_class(page, many=True, context={"request": request}).data
    return paginator.paginated_data(results)


def item_response(request, key, item, serializer_class, message, status_code=status.HTTP_200_OK):
    return success_response(
        message,
        {key: serializer_class(item, context={"request": request}).data},
        status_code,
    )
