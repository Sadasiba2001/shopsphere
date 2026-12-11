from dataclasses import dataclass

from src.notifications_app.exceptions import InvalidQueueResponse, QueueCommandError
from src.notifications_app.services.queue_message import QueueMessage

GROUP_EXISTS_ERROR = "BUSYGROUP"


MALFORMED_ERROR = "Malformed queue entry"


@dataclass(frozen=True)
class StreamEntry:
    entry_id: str
    message: QueueMessage | None
    raw_fields: tuple = ()


@dataclass(frozen=True)
class StreamStats:
    stream_length: int
    pending: int
    scheduled_retries: int
    dead_letters: int


class EmailStream:

    def __init__(self, client, stream_key, group, dedup_ttl_seconds):
        self._client = client
        self._stream = stream_key
        self._group = group
        self._dedup_ttl = dedup_ttl_seconds
        self._delayed = f"{stream_key}:delayed"
        self._dead = f"{stream_key}:dead"

    def ensure_group(self):
        try:
            self._client.execute("XGROUP", "CREATE", self._stream, self._group, "0", "MKSTREAM")
        except QueueCommandError as error:
            if GROUP_EXISTS_ERROR not in str(error):
                raise

    def publish(self, message):
        marker = self._queued_marker(message.idempotency_key)
        if self._client.execute("EXISTS", marker):
            return False
        self._client.transaction([
            ["XADD", self._stream, "*", *message.to_fields()],
            ["SET", marker, message.message_id, "EX", self._dedup_ttl],
        ])
        return True

    def forget(self, idempotency_key):
        self._client.execute("DEL", self._queued_marker(idempotency_key))

    def read_new(self, consumer, count):
        result = self._client.execute(
            "XREADGROUP", "GROUP", self._group, consumer, "COUNT", count, "STREAMS", self._stream, ">",
        )
        if result is None:
            return []
        if not isinstance(result, list) or len(result) != 1 or not isinstance(result[0], list) or len(result[0]) != 2:
            raise InvalidQueueResponse("XREADGROUP returned an unexpected shape.")
        return self._entries(result[0][1])

    def claim_stale(self, consumer, min_idle_ms, count):
        result = self._client.execute(
            "XAUTOCLAIM", self._stream, self._group, consumer, min_idle_ms, "0-0", "COUNT", count,
        )
        if not isinstance(result, list) or len(result) < 2:
            raise InvalidQueueResponse("XAUTOCLAIM returned an unexpected shape.")
        return self._entries(result[1])

    def ack(self, entry_id):
        self._client.transaction([
            ["XACK", self._stream, self._group, entry_id],
            ["XDEL", self._stream, entry_id],
        ])

    def retry_later(self, entry_id, message, due_at_ms):
        self._client.transaction([
            ["ZADD", self._delayed, due_at_ms, message.to_json()],
            ["XACK", self._stream, self._group, entry_id],
            ["XDEL", self._stream, entry_id],
        ])

    def dead_letter(self, entry_id, dead_fields):
        self._client.transaction([
            ["XADD", self._dead, "*", *dead_fields],
            ["XACK", self._stream, self._group, entry_id],
            ["XDEL", self._stream, entry_id],
        ])

    def promote_due(self, now_ms, count):
        members = self._client.execute("ZRANGEBYSCORE", self._delayed, "-inf", now_ms, "LIMIT", 0, count)
        if not isinstance(members, list):
            raise InvalidQueueResponse("ZRANGEBYSCORE returned an unexpected shape.")
        for member in members:
            try:
                target, entry_fields = self._stream, QueueMessage.from_json(member).to_fields()
            except InvalidQueueResponse:
                target, entry_fields = self._dead, ["raw", str(member), "last_error", MALFORMED_ERROR]
            self._client.transaction([
                ["ZREM", self._delayed, member],
                ["XADD", target, "*", *entry_fields],
            ])
        return len(members)

    def dead_letters(self, count):
        return self._entries(self._client.execute("XRANGE", self._dead, "-", "+", "COUNT", count))

    def remove_dead_letter(self, entry_id):
        self._client.execute("XDEL", self._dead, entry_id)

    def stats(self):
        self.ensure_group()
        length, pending, delayed, dead = self._client.pipeline([
            ["XLEN", self._stream],
            ["XPENDING", self._stream, self._group],
            ["ZCARD", self._delayed],
            ["XLEN", self._dead],
        ])
        if not isinstance(pending, list) or not pending:
            raise InvalidQueueResponse("XPENDING returned an unexpected shape.")
        return StreamStats(
            stream_length=self._as_int(length),
            pending=self._as_int(pending[0]),
            scheduled_retries=self._as_int(delayed),
            dead_letters=self._as_int(dead),
        )

    def _queued_marker(self, idempotency_key):
        return f"{self._stream}:queued:{idempotency_key}"

    @staticmethod
    def _entries(raw_entries):
        if not isinstance(raw_entries, list):
            raise InvalidQueueResponse("Stream entries have an unexpected shape.")
        entries = []
        for raw in raw_entries:
            if raw is None:
                continue
            if not isinstance(raw, list) or len(raw) != 2:
                raise InvalidQueueResponse("Stream entry has an unexpected shape.")
            entries.append(EmailStream._entry(str(raw[0]), raw[1]))
        return entries

    @staticmethod
    def _entry(entry_id, raw_fields):
        safe_fields = tuple(str(item) for item in raw_fields) if isinstance(raw_fields, list) else ()
        try:
            return StreamEntry(entry_id, QueueMessage.from_fields(raw_fields), safe_fields)
        except InvalidQueueResponse:
            return StreamEntry(entry_id, None, safe_fields)

    @staticmethod
    def _as_int(value):
        try:
            return int(value)
        except (TypeError, ValueError) as error:
            raise InvalidQueueResponse("Queue counter is not a number.") from error
