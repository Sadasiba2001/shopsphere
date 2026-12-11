import json
import logging
import re
import time

from django.conf import settings

from src.ai_app.exceptions import AiInvalidResponse, AiNotConfigured, AiUnavailable
from src.ai_app.services.chat_provider import build_chat_provider
from src.ai_app.services.text_safety import clean_output

logger = logging.getLogger(__name__)

STRUCTURED_TEMPERATURE = 0.2
REASONING_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
CODE_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def ensure_ai_available():
    if not settings.AI_ENABLED:
        raise AiUnavailable()
    if not settings.NVIDIA_API_KEY or not settings.NVIDIA_API_URL or not settings.NVIDIA_MODEL:
        raise AiNotConfigured()


def _no_quota():
    return None


class AiService:

    def __init__(self, feature="unspecified", user_id=None, quota=_no_quota, provider_factory=build_chat_provider):
        self._feature = feature
        self._user_id = user_id
        self._quota = quota
        self._provider_factory = provider_factory

    def generate_json(self, system_prompt, context, serializer_class, max_tokens=None, creative=False):
        temperature = settings.AI_TEMPERATURE if creative else STRUCTURED_TEMPERATURE
        content = self._complete(system_prompt, context, max_tokens, temperature, serializer_class.__name__)
        serializer = serializer_class(data=self._parse_json(content))
        if not serializer.is_valid():
            logger.warning(
                "AI output rejected feature=%s task=%s fields=%s",
                self._feature,
                serializer_class.__name__,
                sorted(serializer.errors),
            )
            raise AiInvalidResponse()
        return clean_output(dict(serializer.validated_data))

    def _complete(self, system_prompt, context, max_tokens, temperature, task):
        ensure_ai_available()
        self._quota()
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(context, ensure_ascii=False, default=str)},
        ]
        token_limit = min(max_tokens or settings.AI_MAX_TOKENS, settings.AI_MAX_TOKENS)
        started = time.monotonic()
        completion = self._provider_factory().complete(messages, temperature, token_limit)
        usage = completion.usage
        logger.info(
            "AI usage feature=%s task=%s user=%s prompt_tokens=%s completion_tokens=%s total_tokens=%s "
            "finish_reason=%s latency_ms=%d",
            self._feature,
            task,
            self._user_id,
            usage.get("prompt_tokens"),
            usage.get("completion_tokens"),
            usage.get("total_tokens"),
            completion.finish_reason,
            (time.monotonic() - started) * 1000,
        )
        return completion.content

    @staticmethod
    def _clean(content):
        return REASONING_BLOCK.sub("", content).strip()

    @classmethod
    def _parse_json(cls, content):
        text = CODE_FENCE.sub("", cls._clean(content))
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise AiInvalidResponse()
        try:
            data = json.loads(text[start:end + 1])
        except ValueError as error:
            raise AiInvalidResponse() from error
        if not isinstance(data, dict):
            raise AiInvalidResponse()
        return data
