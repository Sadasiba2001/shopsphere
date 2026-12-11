from unittest.mock import patch

from django.test import override_settings

API_SECRET = "test-cloudinary-api-secret"
CLOUDINARY_SETTINGS = {
    "CLOUDINARY_CLOUD_NAME": "demo-cloud",
    "CLOUDINARY_API_KEY": "123456789012345",
    "CLOUDINARY_API_SECRET": API_SECRET,
    "CLOUDINARY_TIMEOUT": 5,
    "PRODUCT_IMAGE_STORAGE": "cloudinary",
}


def cloudinary_url(public_id):
    return f"https://res.cloudinary.com/demo-cloud/image/upload/v1/{public_id}.webp"


class MockCloudinaryMixin:

    def setUp(self):
        super().setUp()
        settings_override = override_settings(**CLOUDINARY_SETTINGS)
        settings_override.enable()
        self.addCleanup(settings_override.disable)
        uploader_patch = patch("src.common.storage.cloudinary_service.cloudinary.uploader")
        self.cloudinary = uploader_patch.start()
        self.addCleanup(uploader_patch.stop)
        self.cloudinary.upload.side_effect = self._fake_upload
        self.cloudinary.destroy.return_value = {"result": "ok"}
        self.upload_count = 0

    def _fake_upload(self, uploaded_file, **options):
        self.upload_count += 1
        public_id = f"{options['folder']}/image{self.upload_count:03d}"
        return {"secure_url": cloudinary_url(public_id), "public_id": public_id, "version": 1, "format": "webp"}

    def destroyed_public_ids(self):
        return [call.args[0] for call in self.cloudinary.destroy.call_args_list]
