from src.common.exceptions import BadGatewayError, ServiceUnavailableError


class AiUnavailable(ServiceUnavailableError):
    default_message = "AI features are turned off."


class AiNotConfigured(ServiceUnavailableError):
    default_message = "AI features are not configured."


class AiBusy(ServiceUnavailableError):
    default_message = "The AI service is busy. Please try again in a moment."

    def __init__(self, retry_after=None):
        super().__init__()
        self.retry_after = retry_after


class AiTimeout(ServiceUnavailableError):
    default_message = "The AI service took too long to answer. Please try again."


class AiProviderError(BadGatewayError):
    default_message = "The AI service could not process the request."


class AiInvalidResponse(BadGatewayError):
    default_message = "The AI service returned an answer we couldn't use. Please try again."
