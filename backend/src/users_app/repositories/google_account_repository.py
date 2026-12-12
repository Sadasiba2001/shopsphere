from src.users_app.models import GoogleAccount


class GoogleAccountRepository:

    @staticmethod
    def get_user_by_subject(subject):
        account = GoogleAccount.objects.select_related("user").filter(subject=subject).first()
        return None if account is None else account.user

    @staticmethod
    def is_linked(user_id):
        return GoogleAccount.objects.filter(user_id=user_id).exists()

    @staticmethod
    def subject_exists(subject):
        return GoogleAccount.objects.filter(subject=subject).exists()

    @staticmethod
    def create(user, subject, email):
        return GoogleAccount.objects.create(user=user, subject=subject, email=email)

    @staticmethod
    def delete_for_user(user_id):
        GoogleAccount.objects.filter(user_id=user_id).delete()
