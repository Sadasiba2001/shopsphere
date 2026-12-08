from django.conf import settings
from django.db import models
from django.db.models import Q

from src.users_app.models import User


class AddressType(models.TextChoices):
    HOME = "HOME", "Home"
    WORK = "WORK", "Work"
    OTHER = "OTHER", "Other"


class Address(models.Model):

    Type = AddressType

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="addresses",
        limit_choices_to={"role": User.Role.CUSTOMER},
    )
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=10)
    country = models.CharField(max_length=2, default="IN")
    address_type = models.CharField(max_length=5, choices=AddressType.choices, default=AddressType.HOME)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_default", "-created_at", "-id"]
        verbose_name_plural = "addresses"
        constraints = [
            models.UniqueConstraint(
                fields=["customer"],
                condition=Q(is_default=True),
                name="address_single_default_per_customer",
            ),
            models.CheckConstraint(
                condition=Q(address_type__in=AddressType.values),
                name="address_type_valid",
            ),
        ]
        indexes = [
            models.Index(fields=["customer", "-created_at"], name="address_customer_created_idx"),
        ]

    def __str__(self):
        return f"Address {self.pk} of customer {self.customer_id}"
