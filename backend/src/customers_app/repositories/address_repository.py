from django.utils import timezone

from src.customers_app.models import Address


class AddressRepository:

    @staticmethod
    def list_for_customer(customer_id):
        return Address.objects.filter(customer_id=customer_id)

    @staticmethod
    def get_for_customer(address_id, customer_id):
        return Address.objects.filter(pk=address_id, customer_id=customer_id).first()

    @staticmethod
    def has_any(customer_id):
        return Address.objects.filter(customer_id=customer_id).exists()

    @staticmethod
    def newest_for_customer(customer_id):
        return Address.objects.filter(customer_id=customer_id).order_by("-created_at", "-id").first()

    @staticmethod
    def create(customer_id, **fields):
        return Address.objects.create(customer_id=customer_id, **fields)

    @staticmethod
    def update_fields(address, changes):
        for field_name, value in changes.items():
            setattr(address, field_name, value)
        address.save(update_fields=[*changes, "updated_at"])
        return address

    @staticmethod
    def clear_default(customer_id):
        Address.objects.filter(customer_id=customer_id, is_default=True).update(
            is_default=False,
            updated_at=timezone.now(),
        )

    @staticmethod
    def mark_default(address_id):
        Address.objects.filter(pk=address_id).update(is_default=True, updated_at=timezone.now())

    @staticmethod
    def delete(address):
        address.delete()

    @staticmethod
    def delete_all_for_customer(customer_id):
        Address.objects.filter(customer_id=customer_id).delete()
