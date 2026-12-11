from src.common.exceptions import ConflictError, NotFoundError


class ReturnNotFound(NotFoundError):
    default_message = "Return request not found."


class ReturnNotAllowed(ConflictError):
    default_message = "This item can't be returned."


class InvalidReturnTransition(ConflictError):

    def __init__(self, done_label):
        super().__init__(f"This return request can't be {done_label} in its current status.")


class ReturnNotRefundable(ConflictError):
    default_message = "There is nothing left to refund for this return."
