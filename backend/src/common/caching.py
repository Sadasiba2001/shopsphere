import hashlib
import logging
import threading
import time
import uuid

from django.core.cache import caches
from django.db import transaction

logger = logging.getLogger(__name__)

BUILD_LOCK_SECONDS = 10
BUILD_WAIT_SECONDS = 0.05
BUILD_WAIT_ATTEMPTS = 20


def cache_key(*parts):
    return hashlib.sha256("|".join(str(part) for part in parts).encode()).hexdigest()


class VersionedCache:

    def __init__(self, namespace, alias):
        self._namespace = namespace
        self._alias = alias
        self._version_key = f"{namespace}:version"
        self._thread_state = threading.local()

    def get_or_build(self, key, build, timeout):
        if timeout <= 0:
            return build()
        entry_key = f"{self._namespace}:entry:{key}"
        version, value, found = self._read(entry_key)
        if found:
            return value
        version = self._ensure_version(version)
        lock_key = f"{entry_key}:lock"
        acquired = self._safely(self._cache.add, lock_key, True, BUILD_LOCK_SECONDS)
        if acquired is False:
            value, found = self._wait_for(entry_key, version)
            if found:
                return value
        try:
            value = build()
            self._store(entry_key, version, value, timeout)
            return value
        finally:
            if acquired:
                self._safely(self._cache.delete, lock_key)

    def invalidate(self):
        connection = transaction.get_connection()
        if connection.in_atomic_block:
            if not self._bump_scheduled(connection):
                transaction.on_commit(self._bump)
            elif getattr(self._thread_state, "unchanged_since_bump", False):
                return
        self._bump()

    @property
    def _cache(self):
        return caches[self._alias]

    def _read(self, entry_key):
        cached = self._safely(self._cache.get_many, [self._version_key, entry_key]) or {}
        version = cached.get(self._version_key)
        entry = cached.get(entry_key)
        if version is not None and entry is not None and entry[0] == version:
            return version, entry[1], True
        return version, None, False

    def _ensure_version(self, version):
        if version is not None:
            return version
        token = uuid.uuid4().hex
        if self._safely(self._cache.add, self._version_key, token, None):
            return token
        return self._safely(self._cache.get, self._version_key)

    def _wait_for(self, entry_key, version):
        for _ in range(BUILD_WAIT_ATTEMPTS):
            time.sleep(BUILD_WAIT_SECONDS)
            current_version, value, found = self._read(entry_key)
            if found or current_version != version:
                return value, found
        return None, False

    def _store(self, entry_key, version, value, timeout):
        if version is None:
            return
        self._safely(self._cache.set, entry_key, (version, value), timeout)
        self._thread_state.unchanged_since_bump = False

    def _bump(self):
        self._safely(self._cache.set, self._version_key, uuid.uuid4().hex, None)
        self._thread_state.unchanged_since_bump = True

    def _bump_scheduled(self, connection):
        return any(callback[1] == self._bump for callback in connection.run_on_commit)

    def _safely(self, operation, *args):
        try:
            return operation(*args)
        except Exception:
            logger.warning("The %s cache is unavailable; serving without it.", self._namespace, exc_info=True)
            return None
