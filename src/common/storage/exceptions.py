from src.common.exceptions import BadGatewayError, InvalidInputError, ServiceUnavailableError


class ImageStorageNotConfigured(ServiceUnavailableError):
    default_message = "Image storage is not configured."


class ImageStorageError(BadGatewayError):
    default_message = "The image could not be stored. Please try again."


class InvalidImage(InvalidInputError):
    default_message = "The file is not a valid JPEG, PNG or WebP image."
    field = "image"
