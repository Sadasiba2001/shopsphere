from decimal import Decimal

from src.delivery_app.repositories.delivery_pricing_repository import DeliveryPricingRepository

NO_CHARGE = Decimal("0.00")


class DeliveryPricingService:

    def __init__(self, repository=DeliveryPricingRepository):
        self._repository = repository

    def charge_for(self, items_total):
        pricing = self._repository.current()
        if pricing is None:
            return NO_CHARGE
        minimum = pricing.free_delivery_minimum
        if minimum is not None and items_total >= minimum:
            return NO_CHARGE
        return pricing.charge

    def get_current(self):
        return self._repository.current()

    def list_changes(self):
        return self._repository.list_changes()

    def set_pricing(self, admin, charge, free_delivery_minimum=None):
        return self._repository.create(
            charge=charge,
            free_delivery_minimum=free_delivery_minimum,
            created_by=admin,
        )
