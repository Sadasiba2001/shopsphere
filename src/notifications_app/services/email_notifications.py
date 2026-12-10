from src.notifications_app.services.templated_notifications import TemplatedNotifications, frontend_link

WELCOME_SUBJECT = "Welcome to ShopSphere"
PASSWORD_RESET_SUBJECT = "Reset your ShopSphere password"
SHOP_APPROVED_SUBJECT = "Your ShopSphere shop has been approved"
SHOP_REJECTED_SUBJECT = "Update needed for your ShopSphere shop"
SHOP_SUSPENDED_SUBJECT = "Your ShopSphere shop has been suspended"
SHOP_REACTIVATED_SUBJECT = "Your ShopSphere shop is active again"


class EmailNotifications(TemplatedNotifications):

    def send_welcome(self, user):
        context = {"first_name": user.first_name, "is_seller": user.role == user.Role.SELLER}
        return self._send(user.email, WELCOME_SUBJECT, "emails/welcome.html", context)

    def send_password_reset(self, user, reset_link, valid_minutes):
        text = (
            f"Hello {user.first_name},\n\n"
            f"Use the link below to reset your ShopSphere password. "
            f"It expires in {valid_minutes} minutes.\n\n"
            f"{reset_link}\n\n"
            f"If you did not request a password reset, you can ignore this email."
        )
        context = {"first_name": user.first_name, "reset_link": reset_link, "valid_minutes": valid_minutes}
        return self._send(user.email, PASSWORD_RESET_SUBJECT, "emails/password_reset.html", context, text)

    def send_shop_approved(self, shop):
        context = {"first_name": shop.owner.first_name, "shop_name": shop.name}
        return self._send(shop.owner.email, SHOP_APPROVED_SUBJECT, "emails/shop_approved.html", context)

    def send_shop_rejected(self, shop):
        context = {
            "first_name": shop.owner.first_name,
            "shop_name": shop.name,
            "rejection_reason": shop.rejection_reason,
        }
        return self._send(shop.owner.email, SHOP_REJECTED_SUBJECT, "emails/shop_rejected.html", context)

    def send_shop_suspended(self, shop):
        context = {
            "first_name": shop.owner.first_name,
            "shop_name": shop.name,
            "suspension_reason": shop.suspension_reason,
            "action_url": frontend_link("/seller/shop"),
        }
        return self._send(shop.owner.email, SHOP_SUSPENDED_SUBJECT, "emails/shop_suspended.html", context)

    def send_shop_reactivated(self, shop):
        context = {
            "first_name": shop.owner.first_name,
            "shop_name": shop.name,
            "action_url": frontend_link("/seller/shop"),
        }
        return self._send(shop.owner.email, SHOP_REACTIVATED_SUBJECT, "emails/shop_reactivated.html", context)
