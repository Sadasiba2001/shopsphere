from dataclasses import dataclass
from io import BytesIO

from django.conf import settings
from PIL import Image, ImageOps

from src.common.storage.exceptions import InvalidImage

ACCEPTED_FORMATS = ("JPEG", "PNG", "WEBP")
OUTPUT_FORMAT = "WEBP"
OUTPUT_EXTENSION = ".webp"
MAX_PIXELS = 50_000_000
SQUARE_TOLERANCE = 0.01
DECODE_ERRORS = (OSError, SyntaxError, ValueError, Image.DecompressionBombError)


@dataclass(frozen=True)
class ProcessedImage:
    content: bytes
    thumbnail: bytes
    width: int
    height: int


class ImageProcessor:

    def process(self, uploaded_file):
        image = self._decode(uploaded_file)
        self._ensure_acceptable_dimensions(image)
        full_size = self._fit(image, settings.PRODUCT_IMAGE_MAX_DIMENSION)
        thumbnail = self._square(image, settings.PRODUCT_IMAGE_THUMBNAIL_DIMENSION)
        return ProcessedImage(
            content=self._encode(full_size),
            thumbnail=self._encode(thumbnail),
            width=full_size.width,
            height=full_size.height,
        )

    @classmethod
    def _decode(cls, uploaded_file):
        uploaded_file.seek(0)
        try:
            with Image.open(uploaded_file, formats=ACCEPTED_FORMATS) as source:
                if source.width * source.height > MAX_PIXELS:
                    raise InvalidImage("The image has too many pixels. Upload a smaller version.")
                source.load()
                oriented = ImageOps.exif_transpose(source)
        except DECODE_ERRORS as error:
            raise InvalidImage() from error
        return cls._normalize_mode(oriented)

    @staticmethod
    def _normalize_mode(image):
        if image.mode in ("RGB", "RGBA"):
            return image
        converted = image.convert("RGBA" if image.has_transparency_data else "RGB")
        converted.info.pop("icc_profile", None)
        return converted

    @staticmethod
    def _ensure_acceptable_dimensions(image):
        minimum = settings.PRODUCT_IMAGE_MIN_DIMENSION
        if min(image.size) < minimum:
            raise InvalidImage(
                f"The image must be at least {minimum} × {minimum} pixels. "
                f"This one is {image.width} × {image.height}."
            )
        if max(image.size) - min(image.size) > max(image.size) * SQUARE_TOLERANCE:
            raise InvalidImage(
                f"The image must be square (1:1). This one is {image.width} × {image.height} pixels."
            )

    @staticmethod
    def _square(image, side):
        side = min(side, *image.size)
        return ImageOps.fit(image, (side, side), Image.Resampling.LANCZOS)

    @staticmethod
    def _fit(image, longest_side):
        if max(image.size) <= longest_side:
            return image
        resized = image.copy()
        resized.thumbnail((longest_side, longest_side), Image.Resampling.LANCZOS)
        return resized

    @staticmethod
    def _encode(image):
        buffer = BytesIO()
        image.save(
            buffer,
            format=OUTPUT_FORMAT,
            quality=settings.PRODUCT_IMAGE_QUALITY,
            icc_profile=image.info.get("icc_profile"),
            exif=b"",
        )
        return buffer.getvalue()
