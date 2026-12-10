from src.common.exceptions import BadGatewayError, InvalidInputError


class ImageStorageError(BadGatewayError):
    default_message = "The image could not be stored. Please try again."


class InvalidImage(InvalidInputError):
    default_message = "The file is not a valid JPEG, PNG or WebP image."
    field = "image"
