from src.delivery_app.models import DeliveryPricing


class DeliveryPricingRepository:

    @staticmethod
    def current():
        return DeliveryPricing.objects.first()

    @staticmethod
    def list_changes():
        return DeliveryPricing.objects.select_related("created_by")

    @staticmethod
    def create(**fields):
        return DeliveryPricing.objects.create(**fields)
