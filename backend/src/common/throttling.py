import hashlib

from rest_framework.exceptions import Throttled
from rest_framework.throttling import SimpleRateThrottle


class ClientRateThrottle(SimpleRateThrottle):
    methods = ()

    def allow_request(self, request, view):
        if self.methods and request.method not in self.methods:
            return True
        return super().allow_request(request, view)

    def get_cache_key(self, request, view):
        user = getattr(request, "user", None)
        ident = f"user-{user.pk}" if user is not None and user.is_authenticated else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class SharedRateThrottle(SimpleRateThrottle):

    def get_cache_key(self, request, view):
        return self.cache_format % {"scope": self.scope, "ident": "all"}


class EmailRateThrottle(SimpleRateThrottle):
    field = "email"

    def get_cache_key(self, request, view):
        data = request.data if hasattr(request.data, "get") else {}
        email = data.get(self.field)
        if not isinstance(email, str) or not email.strip():
            return None
        digest = hashlib.sha256(email.strip().lower().encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": digest}


def _class_name(scope):
    return "".join(part.title() for part in scope.split("_")) + "Throttle"


def client_throttle(scope, methods=()):
    return type(_class_name(scope), (ClientRateThrottle,), {"scope": scope, "methods": tuple(methods)})


def shared_throttle(scope):
    return type(_class_name(scope), (SharedRateThrottle,), {"scope": scope})


def email_throttle(scope):
    return type(_class_name(scope), (EmailRateThrottle,), {"scope": scope})


def enforce_throttles(request, view, throttle_classes):
    waits = []
    for throttle_class in throttle_classes:
        throttle = throttle_class()
        if not throttle.allow_request(request, view):
            waits.append(throttle.wait())
    if waits:
        known = [wait for wait in waits if wait is not None]
        raise Throttled(max(known) if known else None)
