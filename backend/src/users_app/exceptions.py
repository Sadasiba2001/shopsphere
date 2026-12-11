from src.common.exceptions import (
    AuthenticationError,
    ConflictError,
    ForbiddenError,
    InvalidInputError,
    NotFoundError,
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


class UserNotFound(NotFoundError):
    default_message = "User not found."


class CannotManageOwnAccount(ForbiddenError):
    default_message = "You cannot change the status of your own account."


class ProtectedAdminAccount(ForbiddenError):
    default_message = "Administrator accounts cannot be suspended or deactivated here."


class InvalidAccountTransition(ConflictError):
    field = "account_status"

    def __init__(self, action, current_status):
        super().__init__(f"Cannot {action.lower()} an account whose status is {current_status}.")


class IncorrectPassword(InvalidInputError):
    default_message = "Password is incorrect."
    field = "password"


class AccountAlreadyDeleted(ConflictError):
    default_message = "This account has already been deleted."


class CannotDeleteOwnAccount(ForbiddenError):
    default_message = "You cannot delete your own administrator account."


class AdminAccountNotDeletable(ForbiddenError):
    default_message = "Administrator accounts cannot be deleted here."


class AccountDeletionBlocked(ConflictError):
    default_message = "This account cannot be deleted yet."

    def __init__(self, blockers):
        super().__init__(errors={blocker.code.lower(): [blocker.message] for blocker in blockers})
