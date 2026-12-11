from pathlib import Path

from rest_framework import serializers

MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
ALLOWED_IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".webp"})
SIGNATURE_LENGTH = 12


def _has_image_signature(header):
    return (
        header.startswith(b"\xff\xd8\xff")
        or header.startswith(b"\x89PNG\r\n\x1a\n")
        or (header[:4] == b"RIFF" and header[8:12] == b"WEBP")
    )


def validate_image_file(uploaded_file):
    if not uploaded_file.size:
        raise serializers.ValidationError("The image file is empty.")
    if uploaded_file.size > MAX_IMAGE_SIZE_BYTES:
        raise serializers.ValidationError("Image must be 5 MB or smaller.")
    if Path(uploaded_file.name).suffix.lower() not in ALLOWED_IMAGE_EXTENSIONS:
        raise serializers.ValidationError("Upload a JPEG, PNG or WebP image.")
    uploaded_file.seek(0)
    header = uploaded_file.read(SIGNATURE_LENGTH)
    uploaded_file.seek(0)
    if not _has_image_signature(header):
        raise serializers.ValidationError("The file is not a valid JPEG, PNG or WebP image.")
    return uploaded_file
