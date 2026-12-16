from django.conf import settings

from src.common.caching import VersionedCache, cache_key

CATALOG_CACHE_ALIAS = "catalog"

catalog_cache = VersionedCache("catalog", CATALOG_CACHE_ALIAS)


def cached_catalog_data(section, request, build):
    key = cache_key(section, request.scheme, request.get_host(), request.get_full_path())
    return catalog_cache.get_or_build(key, build, settings.CATALOG_CACHE_SECONDS[section])
