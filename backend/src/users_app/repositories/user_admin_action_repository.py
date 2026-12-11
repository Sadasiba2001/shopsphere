from src.users_app.models import UserAdminAction


class UserAdminActionRepository:

    @staticmethod
    def record(user, action, reason, performed_by):
        return UserAdminAction.objects.create(user=user, action=action, reason=reason, performed_by=performed_by)

    @staticmethod
    def list_for_user(user_id):
        return UserAdminAction.objects.select_related("performed_by").filter(user_id=user_id)
