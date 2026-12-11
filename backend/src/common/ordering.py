from rest_framework import serializers

DEFAULT_ORDERING = "newest"

DATE_ORDERINGS = {
    "newest": ("-created_at", "-id"),
    "oldest": ("created_at", "id"),
}


def ordering_field(orderings):
    return serializers.ChoiceField(choices=sorted(orderings), required=False)


def apply_ordering(queryset, orderings, ordering=None):
    return queryset.order_by(*orderings[ordering or DEFAULT_ORDERING])
