from src.ai_app.services.ai_service import AiService
from src.common.throttling import client_throttle, enforce_throttles, shared_throttle

DAILY_SCOPE = "ai_daily"
GUEST_DAILY_SCOPE = "ai_guest_daily"
GUEST_TOTAL_SCOPE = "ai_guest_total"


def _is_signed_in(user):
    return user is not None and user.is_authenticated


def quota_throttles(user, scope):
    if _is_signed_in(user):
        return (client_throttle(scope), client_throttle(DAILY_SCOPE))
    return (client_throttle(scope), client_throttle(GUEST_DAILY_SCOPE), shared_throttle(GUEST_TOTAL_SCOPE))


class AiRequestQuota:

    def __init__(self, request, view, scope):
        self._request = request
        self._view = view
        self._throttle_classes = quota_throttles(request.user, scope)
        self._charged = False

    def __call__(self):
        if self._charged:
            return
        self._charged = True
        enforce_throttles(self._request, self._view, self._throttle_classes)


def request_ai_service(request, view, scope):
    user = request.user
    user_id = user.pk if _is_signed_in(user) else None
    return AiService(feature=scope, user_id=user_id, quota=AiRequestQuota(request, view, scope))
