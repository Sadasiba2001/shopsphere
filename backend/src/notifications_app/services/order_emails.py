from src.notifications_app.brand import APP_NAME
from src.notifications_app.services.templated_notifications import MessageNotifications, frontend_link


class OrderEmails(MessageNotifications):

    def send_order_placed(self, order, items):
        paragraphs = [f"Thank you for your order {order.order_number}. We have let the sellers know."]
        if order.payment_status == order.PaymentStatus.UNPAID:
            paragraphs.append("If you haven't paid yet, you can pay from your order page.")
        return self._send_message(
            "order.placed",
            order.customer,
            f"Your {APP_NAME} order {order.order_number}",
            paragraphs,
            frontend_link(f"/my-orders/{order.id}"),
            "View my order",
            items=items,
            totals=self._totals(order),
        )

    def send_new_order(self, shop, order, items):
        return self._send_message(
            "order.new_for_seller",
            shop.owner,
            f"New order {order.order_number} for {shop.name}",
            [f"{shop.name} has a new order. Confirm the items to let the customer know you are preparing them."],
            frontend_link(f"/seller/orders/{order.id}"),
            "View order",
            items=items,
        )

    def send_items_updated(self, shop, order, items, status_label):
        return self._send_message(
            "order.items_updated",
            shop.owner,
            f"Order {order.order_number}: items {status_label.lower()}",
            [f"These items from {shop.name} are now marked as {status_label.lower()}."],
            frontend_link(f"/seller/orders/{order.id}"),
            "View order",
            items=items,
        )

    def send_cancellation_to_customer(self, order, items, reason):
        paragraphs = [f"These items in your order {order.order_number} were cancelled."]
        if order.payment_status != order.PaymentStatus.UNPAID:
            paragraphs.append("What you paid for them is refunded to your original payment method.")
        return self._send_message(
            "order.cancelled_for_customer",
            order.customer,
            self._cancellation_subject(order),
            paragraphs,
            frontend_link(f"/my-orders/{order.id}"),
            "View my order",
            items=items,
            reason=reason,
        )

    def send_cancellation_to_seller(self, shop, order, items, reason):
        return self._send_message(
            "order.cancelled_for_seller",
            shop.owner,
            self._cancellation_subject(order),
            [f"These items from {shop.name} were cancelled, so please don't ship them. Their stock was returned."],
            frontend_link(f"/seller/orders/{order.id}"),
            "View order",
            items=items,
            reason=reason,
        )

    @staticmethod
    def _cancellation_subject(order):
        if order.status == order.Status.CANCELLED:
            return f"Order {order.order_number} was cancelled"
        return f"Items cancelled in order {order.order_number}"

    @staticmethod
    def _totals(order):
        totals = [("Subtotal", order.subtotal)]
        if order.discount_amount:
            totals.append(("Discounts", f"-{order.discount_amount}"))
        if order.coupon_discount:
            totals.append((f"Coupon {order.coupon_code}", f"-{order.coupon_discount}"))
        if order.delivery_charge:
            totals.append(("Delivery", order.delivery_charge))
        return [*totals, ("Total", order.total_amount)]
