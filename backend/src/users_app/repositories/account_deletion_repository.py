from src.users_app.models import AccountDeletion


class AccountDeletionRepository:

    @staticmethod
    def record(user, initiated_by, performed_by, reason):
        return AccountDeletion.objects.create(
            user=user,
            initiated_by=initiated_by,
            performed_by_id=performed_by.id,
            reason=reason,
        )

    @classmethod
    def get_for_user(cls, user_id):
        return cls._detailed().filter(user_id=user_id).first()

    @classmethod
    def list_all(cls, filters):
        deletions = cls._detailed()
        if filters.get("role"):
            deletions = deletions.filter(user__role=filters["role"])
        if filters.get("initiated_by"):
            deletions = deletions.filter(initiated_by=filters["initiated_by"])
        return deletions

    @staticmethod
    def _detailed():
        return AccountDeletion.objects.select_related("user", "performed_by")
