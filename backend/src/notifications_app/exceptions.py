from src.common.exceptions import ServiceUnavailableError


class EmailDeliveryError(Exception):
    pass


class PermanentEmailError(EmailDeliveryError):
    pass


class EmailConfigurationError(PermanentEmailError):
    pass


class EmailQueueError(Exception):
    pass


class EmailQueueUnavailable(EmailQueueError):
    pass


class InvalidQueueResponse(EmailQueueError):
    pass


class QueueCommandError(EmailQueueError):
    pass


class EmailQueueDisabled(ServiceUnavailableError):
    default_message = "The email queue is turned off."


class EmailQueueNotReachable(ServiceUnavailableError):
    default_message = "The email queue can't be reached right now."