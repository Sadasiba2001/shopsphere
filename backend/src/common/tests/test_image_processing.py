from io import BytesIO

from django.test import SimpleTestCase, override_settings
from PIL import Image

from src.common.storage.exceptions import InvalidImage
from src.common.storage.image_processing import ImageProcessor
from src.products_app.tests.helpers import IMAGE_DIMENSION_SETTINGS, image_bytes, uploaded_image

ORIENTATION_TAG = 0x0112
DESCRIPTION_TAG = 0x010E


def decode(content):
    return Image.open(BytesIO(content))


@override_settings(**IMAGE_DIMENSION_SETTINGS)
class ImageProcessorTests(SimpleTestCase):

    def process(self, content, name="photo.png"):
        return ImageProcessor().process(uploaded_image(name, content))

    def test_recommended_size_is_stored_unchanged(self):
        for image_format in ("JPEG", "PNG", "WEBP"):
            with self.subTest(image_format=image_format):
                processed = self.process(image_bytes(image_format, (1200, 1200)))

                self.assertEqual((processed.width, processed.height), (1200, 1200))
                self.assertEqual(decode(processed.content).size, (1200, 1200))
                self.assertEqual(decode(processed.thumbnail).size, (400, 400))

    def test_large_image_is_reduced(self):
        processed = self.process(image_bytes("JPEG", (2400, 2400)))

        self.assertEqual((processed.width, processed.height), (1200, 1200))
        self.assertEqual(decode(processed.content).size, (1200, 1200))

    @override_settings(PRODUCT_IMAGE_MIN_DIMENSION=100)
    def test_small_image_is_never_enlarged(self):
        processed = self.process(image_bytes(size=(150, 150)))

        self.assertEqual((processed.width, processed.height), (150, 150))
        self.assertEqual(decode(processed.thumbnail).size, (150, 150))

    def test_non_square_images_are_rejected(self):
        for size in ((1200, 900), (900, 1200), (1200, 1187)):
            with self.subTest(size=size), self.assertRaisesMessage(InvalidImage, "must be square"):
                self.process(image_bytes(size=size))

    def test_rounding_difference_is_accepted_with_a_square_thumbnail(self):
        processed = self.process(image_bytes(size=(1000, 990)))

        self.assertEqual((processed.width, processed.height), (1000, 990))
        self.assertEqual(decode(processed.thumbnail).size, (400, 400))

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

        processed = self.process(image_bytes("JPEG", (800, 796), exif=exif))

        self.assertEqual((processed.width, processed.height), (796, 800))
        self.assertEqual(len(decode(processed.content).getexif()), 0)
        self.assertNotIn(b"private location", processed.content)

    def test_image_below_minimum_is_rejected(self):
        with self.assertRaisesMessage(InvalidImage, "at least 600 × 600 pixels. This one is 599 × 599."):
            self.process(image_bytes(size=(599, 599)))

    def test_undecodable_content_is_rejected(self):
        with self.assertRaises(InvalidImage):
            self.process(b"not an image")

    def test_other_formats_are_rejected(self):
        with self.assertRaises(InvalidImage):
            self.process(image_bytes("GIF"))
