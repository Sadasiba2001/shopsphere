import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import requests
from django.conf import settings

from src.ai_app.exceptions import AiBusy, AiInvalidResponse, AiProviderError, AiTimeout

logger = logging.getLogger(__name__)

RATE_LIMITED_STATUS = 429
MAX_RETRY_AFTER_SECONDS = 300
_shared_session = None


@dataclass(frozen=True)
class ChatCompletion:
    content: str
    usage: dict = field(default_factory=dict)
    finish_reason: str | None = None


class ChatProvider(ABC):

    @abstractmethod
    def complete(self, messages, temperature, max_tokens):
        raise NotImplementedError


class OpenAICompatibleChatProvider(ChatProvider):

    def __init__(self, api_url, api_key, model, timeout, session=None):
        self._api_url = api_url
        self._headers = {"Authorization": f"Bearer {api_key}", "Accept": "application/json"}
        self._model = model
        self._timeout = timeout
        self._session = session or requests.Session()

    def complete(self, messages, temperature, max_tokens):
        body = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        return self._completion(self._post(body))

    def _post(self, body):
        try:
            response = self._session.post(self._api_url, json=body, headers=self._headers, timeout=self._timeout)
        except requests.Timeout as error:
            logger.warning("AI provider request timed out.")
            raise AiTimeout() from error
        except requests.RequestException as error:
            logger.warning("AI provider request failed (%s).", type(error).__name__)
            raise AiProviderError() from error
        if response.status_code == RATE_LIMITED_STATUS:
            logger.warning("AI provider rate limit reached.")
            raise AiBusy(retry_after=self._retry_after(response))
        if response.status_code >= 400:
            logger.warning("AI provider returned HTTP %s.", response.status_code)
            raise AiProviderError()
        return response

    @staticmethod
    def _retry_after(response):
        try:
            seconds = int(response.headers.get("Retry-After", ""))
        except ValueError:
            return None
        return min(max(seconds, 1), MAX_RETRY_AFTER_SECONDS)

    @staticmethod
    def _completion(response):
        try:
            payload = response.json()
            choice = payload["choices"][0]
            content = choice["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as error:
            logger.warning("AI provider returned a malformed response.")
            raise AiInvalidResponse() from error
        if not isinstance(content, str) or not content.strip():
            logger.warning("AI provider returned an empty answer.")
            raise AiInvalidResponse()
        usage = payload.get("usage") if isinstance(payload.get("usage"), dict) else {}
        return ChatCompletion(content=content, usage=usage, finish_reason=choice.get("finish_reason"))


def _session():
    global _shared_session
    if _shared_session is None:
        _shared_session = requests.Session()
    return _shared_session


def build_chat_provider():
    return OpenAICompatibleChatProvider(
        settings.NVIDIA_API_URL,
        settings.NVIDIA_API_KEY,
        settings.NVIDIA_MODEL,
        settings.AI_REQUEST_TIMEOUT,
        session=_session(),
    )
