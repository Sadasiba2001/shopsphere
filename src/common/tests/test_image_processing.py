from io import BytesIO

from django.test import SimpleTestCase, override_settings
from PIL import Image

from src.common.storage.exceptions import InvalidImage
from src.common.storage.image_processing import ImageProcessor
from src.products_app.tests.helpers import image_bytes, uploaded_image

ORIENTATION_TAG = 0x0112
DESCRIPTION_TAG = 0x010E


def decode(content):
    return Image.open(BytesIO(content))


class ImageProcessorTests(SimpleTestCase):

    def process(self, content, name="photo.png"):
        return ImageProcessor().process(uploaded_image(name, content))

    def test_large_image_is_reduced_with_its_aspect_ratio(self):
        processed = self.process(image_bytes("JPEG", (3200, 1600)))

        self.assertEqual((processed.width, processed.height), (1600, 800))
        self.assertEqual(decode(processed.content).size, (1600, 800))
        self.assertEqual(decode(processed.thumbnail).size, (400, 200))

    def test_small_image_is_never_enlarged(self):
        processed = self.process(image_bytes(size=(150, 300)))

        self.assertEqual((processed.width, processed.height), (150, 300))
        self.assertEqual(decode(processed.thumbnail).size, (150, 300))

    def test_transparency_is_kept(self):
        for mode, color in (("RGBA", (0, 0, 255, 0)), ("LA", (10, 0))):
            with self.subTest(mode=mode):
                processed = self.process(image_bytes("PNG", mode=mode, color=color))

                self.assertEqual(decode(processed.content).mode, "RGBA")

    def test_cmyk_image_is_converted(self):
        processed = self.process(image_bytes("JPEG", mode="CMYK", color=(0, 0, 0, 0)))

        self.assertEqual(decode(processed.content).mode, "RGB")

    def test_orientation_is_applied_and_metadata_is_removed(self):
        exif = Image.Exif()
        exif[ORIENTATION_TAG] = 6
        exif[DESCRIPTION_TAG] = "private location"

        processed = self.process(image_bytes("JPEG", (400, 200), exif=exif))

        self.assertEqual((processed.width, processed.height), (200, 400))
        self.assertEqual(len(decode(processed.content).getexif()), 0)
        self.assertNotIn(b"private location", processed.content)

    @override_settings(PRODUCT_IMAGE_MIN_DIMENSION=250)
    def test_image_below_minimum_is_rejected(self):
        with self.assertRaisesMessage(InvalidImage, "at least 250 pixels"):
            self.process(image_bytes(size=(200, 900)))

    def test_undecodable_content_is_rejected(self):
        with self.assertRaises(InvalidImage):
            self.process(b"not an image")

    def test_other_formats_are_rejected(self):
        with self.assertRaises(InvalidImage):
            self.process(image_bytes("GIF"))
