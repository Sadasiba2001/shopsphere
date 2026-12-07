from src.common.exceptions import (
    AuthenticationError,
    ConflictError,
    InvalidInputError,
)


class EmailAlreadyRegistered(ConflictError):
    default_message = "An account with this email already exists."
    field = "email"


class InvalidCredentials(AuthenticationError):
    default_message = "Invalid email or password."


class InvalidRefreshToken(AuthenticationError):
    default_message = "Refresh token is invalid or expired."


class IncorrectCurrentPassword(InvalidInputError):
    default_message = "Current password is incorrect."
    field = "current_password"


class InvalidPasswordResetLink(InvalidInputError):
    default_message = "Password reset link is invalid or has expired."
    field = "token"


class WeakPassword(InvalidInputError):
    default_message = "Validation failed."

    def __init__(self, messages):
        super().__init__(errors={"new_password": list(messages)})


class SellerPhoneRequired(InvalidInputError):
    default_message = "Phone number is required for sellers."
    field = "phone"
