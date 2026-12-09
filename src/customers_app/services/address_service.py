from django.db import IntegrityError, transaction

from src.customers_app.exceptions import AddressChangedConcurrently, AddressNotFound
from src.customers_app.repositories.address_repository import AddressRepository


class AddressService:

    def __init__(self, address_repository=AddressRepository):
        self._address_repository = address_repository

    def list_my_addresses(self, customer):
        return self._address_repository.list_for_customer(customer.id)

    def get_my_address(self, customer, address_id):
        address = self._address_repository.get_for_customer(address_id, customer.id)
        if address is None:
            raise AddressNotFound()
        return address

    def create_address(self, customer, data):
        fields = dict(data)
        make_default = fields.pop("is_default", False)
        try:
            with transaction.atomic():
                if make_default or not self._address_repository.has_any(customer.id):
                    self._address_repository.clear_default(customer.id)
                    fields["is_default"] = True
                address = self._address_repository.create(customer.id, **fields)
        except IntegrityError as error:
            raise AddressChangedConcurrently() from error
        return self.get_my_address(customer, address.id)

    def update_my_address(self, customer, address_id, changes):
        address = self.get_my_address(customer, address_id)
        self._address_repository.update_fields(address, changes)
        return self.get_my_address(customer, address.id)

    def set_default_address(self, customer, address_id):
        address = self.get_my_address(customer, address_id)
        try:
            with transaction.atomic():
                self._address_repository.clear_default(customer.id)
                self._address_repository.mark_default(address.id)
        except IntegrityError as error:
            raise AddressChangedConcurrently() from error
        return self.get_my_address(customer, address.id)

    def delete_my_address(self, customer, address_id):
        address = self.get_my_address(customer, address_id)
        was_default = address.is_default
        try:
            with transaction.atomic():
                self._address_repository.delete(address)
                if was_default:
                    replacement = self._address_repository.newest_for_customer(customer.id)
                    if replacement is not None:
                        self._address_repository.mark_default(replacement.id)
        except IntegrityError as error:
            raise AddressChangedConcurrently() from error
