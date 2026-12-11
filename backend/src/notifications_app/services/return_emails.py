from src.notifications_app.services.templated_notifications import MessageNotifications, frontend_link


class ReturnEmails(MessageNotifications):

    def send_requested_to_seller(self, return_request, note):
        return self._send_to_seller(
            "return.requested_for_seller",
            return_request,
            f"Return requested for order {self._order_number(return_request)}",
            [
                f"A customer wants to return this item. Reason: {return_request.get_reason_display()}.",
                "Review the request and tell us whether you accept it. An admin makes the final decision.",
            ],
            return_request.details,
        )

    def send_approved_to_customer(self, return_request, note):
        return self._send_to_customer(
            "return.approved_for_customer",
            return_request,
            f"Your return {return_request.reference} was approved",
            ["Please send the item back. We start your refund as soon as the item has been received."],
            note,
        )

    def send_approved_to_seller(self, return_request, note):
        return self._send_to_seller(
            "return.approved_for_seller",
            return_request,
            f"Return {return_request.reference} was approved",
            [f"The customer will send back this item from order {self._order_number(return_request)}."],
            note,
        )

    def send_rejected_to_customer(self, return_request, note):
        return self._send_to_customer(
            "return.rejected_for_customer",
            return_request,
            f"Your return {return_request.reference} was not approved",
            [f"We couldn't approve the return of this item from order {self._order_number(return_request)}."],
            note,
        )

    def _send_to_customer(self, event_type, return_request, subject, paragraphs, note):
        return self._send_message(
            event_type,
            return_request.customer,
            subject,
            paragraphs,
            frontend_link(f"/my-returns/{return_request.id}"),
            "View my return",
            items=[return_request.order_item],
            reason=note,
        )

    def _send_to_seller(self, event_type, return_request, subject, paragraphs, note):
        return self._send_message(
            event_type,
            return_request.order_item.shop.owner,
            subject,
            paragraphs,
            frontend_link(f"/seller/returns/{return_request.id}"),
            "View return",
            items=[return_request.order_item],
            reason=note,
        )

    @staticmethod
    def _order_number(return_request):
        return return_request.order_item.order.order_number
