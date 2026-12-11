class DomainError(Exception):
    default_message = "The request could not be processed."
    field = None

    def __init__(self, message=None, errors=None):
        self.message = message or self.default_message
        self.errors = errors if errors is not None else self._field_errors()
        super().__init__(self.message)

    def _field_errors(self):
        if self.field is None:
            return None
        return {self.field: [self.message]}


class InvalidInputError(DomainError):
    pass


class AuthenticationError(DomainError):
    pass


class ConflictError(DomainError):
    pass


class NotFoundError(DomainError):
    pass


class ForbiddenError(DomainError):
    pass


class BadGatewayError(DomainError):
    pass


class ServiceUnavailableError(DomainError):
    pass
