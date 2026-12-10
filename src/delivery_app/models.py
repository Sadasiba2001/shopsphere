from django.conf import settings
from django.db import models
from django.db.models import Q

MONEY_OPTIONS = {"max_digits": 12, "decimal_places": 2}


class DeliveryPricing(models.Model):
    charge = models.DecimalField(**MONEY_OPTIONS)
    free_delivery_minimum = models.DecimalField(null=True, blank=True, **MONEY_OPTIONS)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="delivery_pricing_changes",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name_plural = "delivery pricing"
        constraints = [
            models.CheckConstraint(condition=Q(charge__gte=0), name="delivery_charge_non_negative"),
            models.CheckConstraint(
                condition=Q(free_delivery_minimum__isnull=True) | Q(free_delivery_minimum__gt=0),
                name="delivery_free_minimum_positive",
            ),
        ]

    def __str__(self):
        return f"Delivery charge {self.charge}"
