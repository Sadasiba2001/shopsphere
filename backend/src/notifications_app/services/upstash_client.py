import requests

from src.notifications_app.exceptions import EmailQueueUnavailable, InvalidQueueResponse, QueueCommandError

PIPELINE_PATH = "/pipeline"
TRANSACTION_PATH = "/multi-exec"
MAX_ERROR_LENGTH = 200


class UpstashRestClient:

    def __init__(self, url, token, timeout, session=None):
        self._url = url.rstrip("/")
        self._headers = {"Authorization": f"Bearer {token}"}
        self._timeout = timeout
        self._session = session or requests.Session()

    def execute(self, *command):
        return self._result(self._post("", list(command)))

    def pipeline(self, commands):
        return [self._result(item) for item in self._results_list(self._post(PIPELINE_PATH, commands), commands)]

    def transaction(self, commands):
        return [self._result(item) for item in self._results_list(self._post(TRANSACTION_PATH, commands), commands)]

    def _post(self, path, body):
        try:
            response = self._session.post(self._url + path, json=body, headers=self._headers, timeout=self._timeout)
        except requests.RequestException as error:
            raise EmailQueueUnavailable(f"Upstash request failed ({type(error).__name__}).") from error
        if response.status_code == 401:
            raise EmailQueueUnavailable("Upstash rejected the REST token (HTTP 401).")
        if response.status_code >= 500:
            raise EmailQueueUnavailable(f"Upstash is unavailable (HTTP {response.status_code}).")
        try:
            return response.json()
        except ValueError as error:
            message = f"Upstash returned a non-JSON response (HTTP {response.status_code})."
            raise InvalidQueueResponse(message) from error

    def _results_list(self, body, commands):
        if isinstance(body, dict):
            self._result(body)
        if not isinstance(body, list) or len(body) != len(commands):
            raise InvalidQueueResponse("Upstash returned an unexpected batch response.")
        return body

    @staticmethod
    def _result(body):
        if not isinstance(body, dict):
            raise InvalidQueueResponse("Upstash returned an unexpected response.")
        if "error" in body:
            raise QueueCommandError(str(body["error"])[:MAX_ERROR_LENGTH])
        if "result" not in body:
            raise InvalidQueueResponse("Upstash response has no result.")
        return body["result"]
