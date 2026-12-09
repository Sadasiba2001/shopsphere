from pathlib import Path

from django.core.validators import RegexValidator
from rest_framework import serializers

MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".webp"})

sku_validator = RegexValidator(
    regex=r"^[A-Z0-9][A-Z0-9._-]{0,63}$",
    message="SKU may contain only letters, digits, dots, hyphens and underscores.",
)


def _has_image_signature(header):
    return (
        header.startswith(b"\xff\xd8\xff")
        or header.startswith(b"\x89PNG\r\n\x1a\n")
        or (header[:4] == b"RIFF" and header[8:12] == b"WEBP")
    )


def validate_image_file(uploaded_file):
    if uploaded_file.size > MAX_IMAGE_SIZE_BYTES:
        raise serializers.ValidationError("Image must be 5 MB or smaller.")
    if Path(uploaded_file.name).suffix.lower() not in ALLOWED_IMAGE_EXTENSIONS:
        raise serializers.ValidationError("Upload a JPEG, PNG or WebP image.")
    uploaded_file.seek(0)
    header = uploaded_file.read(12)
    uploaded_file.seek(0)
    if not _has_image_signature(header):
        raise serializers.ValidationError("The file is not a valid JPEG, PNG or WebP image.")
    return uploaded_file
