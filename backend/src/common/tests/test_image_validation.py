from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from rest_framework import serializers

from src.common.storage.image_validation import MAX_IMAGE_SIZE_BYTES, validate_image_file

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WEBP_BYTES = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 64


class ImageValidationTests(SimpleTestCase):

    def test_supported_images_are_accepted(self):
        for name, content in (("a.png", PNG_BYTES), ("a.jpg", JPEG_BYTES), ("a.jpeg", JPEG_BYTES), ("a.webp", WEBP_BYTES)):
            with self.subTest(name=name):
                uploaded = SimpleUploadedFile(name, content)
                self.assertIs(validate_image_file(uploaded), uploaded)

    def test_invalid_files_are_rejected(self):
        cases = {
            "empty": SimpleUploadedFile("empty.png", b""),
            "unsupported extension": SimpleUploadedFile("image.gif", b"GIF89a" + b"\x00" * 64),
            "invalid content": SimpleUploadedFile("fake.png", b"<?php echo 1; ?>"),
            "mismatched content": SimpleUploadedFile("photo.jpg", b"%PDF-1.7" + b"\x00" * 64),
            "oversized": SimpleUploadedFile("big.jpg", JPEG_BYTES + b"\x00" * MAX_IMAGE_SIZE_BYTES),
        }
        for label, uploaded in cases.items():
            with self.subTest(label), self.assertRaises(serializers.ValidationError):
                validate_image_file(uploaded)
