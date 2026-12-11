import json
from dataclasses import asdict, dataclass, fields, replace

from src.notifications_app.exceptions import InvalidQueueResponse

REQUIRED_FIELDS = ("message_id", "idempotency_key", "event_type", "created_at")


@dataclass(frozen=True)
class QueueMessage:
    message_id: str
    idempotency_key: str
    event_type: str
    created_at: str
    attempt: int = 0
    correlation_id: str = ""
    last_error: str = ""

    @classmethod
    def for_outbox(cls, outbox):
        return cls(
            message_id=str(outbox.id),
            idempotency_key=outbox.idempotency_key,
            event_type=outbox.event_type,
            created_at=outbox.created_at.isoformat(),
            correlation_id=outbox.correlation_id,
        )

    @classmethod
    def from_fields(cls, flat_fields):
        if not isinstance(flat_fields, list) or len(flat_fields) % 2:
            raise InvalidQueueResponse("Queue entry fields are malformed.")
        return cls.from_dict(dict(zip(flat_fields[::2], flat_fields[1::2])))

    @classmethod
    def from_json(cls, raw):
        try:
            data = json.loads(raw)
        except (TypeError, ValueError) as error:
            raise InvalidQueueResponse("Scheduled queue entry is not valid JSON.") from error
        return cls.from_dict(data)

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or any(not data.get(name) for name in REQUIRED_FIELDS):
            raise InvalidQueueResponse("Queue entry is missing required fields.")
        known = {field.name for field in fields(cls)}
        values = {key: str(value) for key, value in data.items() if key in known}
        try:
            values["attempt"] = int(values.get("attempt", 0))
        except ValueError as error:
            raise InvalidQueueResponse("Queue entry attempt is not a number.") from error
        return cls(**values)

    def to_fields(self):
        return [item for key, value in asdict(self).items() for item in (key, str(value))]

    def to_json(self):
        return json.dumps(asdict(self), sort_keys=True)

    def after_failure(self, attempt, error):
        return replace(self, attempt=attempt, last_error=error)
