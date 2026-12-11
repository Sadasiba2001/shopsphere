from collections.abc import Mapping

from rest_framework import serializers

FIELD_NOT_ALLOWED_MESSAGE = "This field is not allowed."


class RejectUnknownFieldsMixin:
    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            unknown_fields = sorted(set(data) - set(self.fields))
            if unknown_fields:
                raise serializers.ValidationError(
                    {field_name: [FIELD_NOT_ALLOWED_MESSAGE] for field_name in unknown_fields}
                )
        return super().to_internal_value(data)
