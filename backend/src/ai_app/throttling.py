from src.ai_app.services.ai_service import AiService
from src.common.throttling import client_throttle, enforce_throttles

DAILY_SCOPE = "ai_daily"


class AiRequestQuota:

    def __init__(self, request, view, scope):
        self._request = request
        self._view = view
        self._throttle_classes = (client_throttle(scope), client_throttle(DAILY_SCOPE))
        self._charged = False

    def __call__(self):
        if self._charged:
            return
        self._charged = True
        enforce_throttles(self._request, self._view, self._throttle_classes)


def request_ai_service(request, view, scope):
    user = request.user
    user_id = user.pk if user is not None and user.is_authenticated else None
    return AiService(feature=scope, user_id=user_id, quota=AiRequestQuota(request, view, scope))
