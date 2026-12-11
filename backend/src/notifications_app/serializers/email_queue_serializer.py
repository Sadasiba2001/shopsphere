from rest_framework import serializers

DEAD_LETTER_LIMIT_MAX = 200


class RedisQueueStatsSerializer(serializers.Serializer):
    stream_length = serializers.IntegerField()
    pending = serializers.IntegerField()
    scheduled_retries = serializers.IntegerField()
    dead_letters = serializers.IntegerField()


class EmailQueueStatusSerializer(serializers.Serializer):
    enabled = serializers.BooleanField()
    outbox = serializers.DictField(child=serializers.IntegerField())
    redis_available = serializers.BooleanField()
    redis = RedisQueueStatsSerializer(allow_null=True)


class DeadLetterSerializer(serializers.Serializer):
    entry_id = serializers.CharField()
    message_id = serializers.CharField()
    event_type = serializers.CharField()
    attempts = serializers.IntegerField()
    last_error = serializers.CharField()
    created_at = serializers.CharField()


class DeadLetterQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(min_value=1, max_value=DEAD_LETTER_LIMIT_MAX, default=50)
