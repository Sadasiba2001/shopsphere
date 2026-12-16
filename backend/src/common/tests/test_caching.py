import threading
from unittest import mock

from django.core.cache import caches
from django.test import SimpleTestCase, override_settings

from src.common.caching import VersionedCache

TEST_CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
    "versioned-test": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "versioned-test"},
}


@override_settings(CACHES=TEST_CACHES)
class VersionedCacheTests(SimpleTestCase):

    def setUp(self):
        caches["versioned-test"].clear()
        self.cache = VersionedCache("test", "versioned-test")

    def test_builds_once_and_reuses_the_value(self):
        build = mock.Mock(return_value={"value": 1})

        first = self.cache.get_or_build("key", build, 60)
        second = self.cache.get_or_build("key", build, 60)

        self.assertEqual(first, second)
        build.assert_called_once()

    def test_invalidate_forces_a_rebuild(self):
        build = mock.Mock(side_effect=["old", "new"])
        self.cache.get_or_build("key", build, 60)

        self.cache.invalidate()

        self.assertEqual(self.cache.get_or_build("key", build, 60), "new")

    def test_zero_timeout_skips_the_cache(self):
        build = mock.Mock(return_value="fresh")

        self.cache.get_or_build("key", build, 0)
        self.cache.get_or_build("key", build, 0)

        self.assertEqual(build.call_count, 2)

    def test_waits_for_a_concurrent_build_instead_of_building_again(self):
        started = threading.Event()
        release = threading.Event()
        builds = []

        def slow_build():
            builds.append("slow")
            started.set()
            release.wait(2)
            return "shared"

        worker = threading.Thread(target=lambda: self.cache.get_or_build("key", slow_build, 60))
        worker.start()
        started.wait(2)
        threading.Timer(0.1, release.set).start()

        value = self.cache.get_or_build("key", lambda: builds.append("second") or "second", 60)
        worker.join(2)

        self.assertEqual(value, "shared")
        self.assertEqual(builds, ["slow"])

    def test_unavailable_cache_falls_back_to_building(self):
        backend = caches["versioned-test"]
        with mock.patch.object(backend, "get_many", side_effect=ConnectionError("down")), \
                mock.patch.object(backend, "add", side_effect=ConnectionError("down")), \
                mock.patch.object(backend, "set", side_effect=ConnectionError("down")), \
                self.assertLogs("src.common.caching", level="WARNING"):
            self.assertEqual(self.cache.get_or_build("key", lambda: "fresh", 60), "fresh")
            self.cache.invalidate()
