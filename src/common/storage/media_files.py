import logging

from django.core.files.storage import default_storage

logger = logging.getLogger(__name__)

ABSOLUTE_URL_PREFIXES = ("https://", "http://")


def resolve_image_url(value, request=None):
    if not value:
        return None
    if value.startswith(ABSOLUTE_URL_PREFIXES):
        return value
    url = default_storage.url(value)
    return request.build_absolute_uri(url) if request else url


def delete_local_file(name):
    try:
        default_storage.delete(name)
    except OSError as error:
        logger.warning("Local media file %s could not be deleted: %s", name, type(error).__name__)
