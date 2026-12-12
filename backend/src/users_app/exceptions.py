from src.common.exceptions import (
    AuthenticationError,
    ConflictError,
    ForbiddenError,
    InvalidInputError,
    NotFoundError,
    ServiceUnavailableError,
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


class InvalidGoogleToken(AuthenticationError):
    default_message = "Google sign-in failed. Please try again."


class GoogleEmailNotVerified(AuthenticationError):
    default_message = "Your Google email address is not verified."


class GoogleSignInUnavailable(ServiceUnavailableError):
    default_message = "Google sign-in is not available right now."


class GoogleAccountNotLinked(ConflictError):
    default_message = (
        "An account with this email already exists. Sign in with your password, "
        "then connect Google from your account settings."
    )
    field = "email"


class GoogleAccountAlreadyLinked(ConflictError):
    default_message = "A Google account is already connected to this account."


class GoogleAccountInUse(ConflictError):
    default_message = "This Google account is already connected to another account."


class GoogleEmailMismatch(InvalidInputError):
    default_message = "Use the Google account with the same email address as this account."
    field = "id_token"


class GoogleSignInNotAllowed(ForbiddenError):
    default_message = "Google sign-in is not available for this account."


class AccountInactive(ForbiddenError):
    default_message = "This account is not active. Contact support for help."
