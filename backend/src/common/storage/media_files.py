from django.core.files.storage import default_storage

ABSOLUTE_URL_PREFIXES = ("https://", "http://")


def resolve_image_url(value, request=None):
    if not value:
        return None
    if value.startswith(ABSOLUTE_URL_PREFIXES):
        return value
    url = default_storage.url(value)
    return request.build_absolute_uri(url) if request else url
