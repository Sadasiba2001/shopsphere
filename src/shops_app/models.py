from django.conf import settings
from django.db import models
from django.db.models import Q

from src.users_app.models import User


class ShopApprovalStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    PENDING = "PENDING", "Pending"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"
    SUSPENDED = "SUSPENDED", "Suspended"
    CLOSED = "CLOSED", "Closed"


class Shop(models.Model):

    ApprovalStatus = ShopApprovalStatus

    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="shop",
        limit_choices_to={"role": User.Role.SELLER},
    )
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True, editable=False)
    description = models.TextField(blank=True)
    business_email = models.EmailField(blank=True)
    business_phone = models.CharField(max_length=15, blank=True)
    gst_number = models.CharField(max_length=15, blank=True)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=10, blank=True)
    country = models.CharField(max_length=2, default="IN")
    approval_status = models.CharField(
        max_length=10,
        choices=ShopApprovalStatus.choices,
        default=ShopApprovalStatus.DRAFT,
    )
    rejection_reason = models.TextField(blank=True)
    suspension_reason = models.TextField(blank=True)
    suspended_at = models.DateTimeField(null=True, blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_shops",
        limit_choices_to={"role": User.Role.ADMIN},
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(approval_status__in=ShopApprovalStatus.values),
                name="shop_approval_status_valid",
            ),
            models.CheckConstraint(
                condition=~Q(approval_status=ShopApprovalStatus.REJECTED) | ~Q(rejection_reason=""),
                name="shop_rejection_requires_reason",
            ),
            models.CheckConstraint(
                condition=~Q(approval_status=ShopApprovalStatus.SUSPENDED)
                | (~Q(suspension_reason="") & Q(suspended_at__isnull=False)),
                name="shop_suspension_requires_reason",
            ),
            models.UniqueConstraint(
                fields=["gst_number"],
                condition=~Q(gst_number="") & ~Q(approval_status=ShopApprovalStatus.CLOSED),
                name="shop_gst_number_unique_when_set",
            ),
        ]
        indexes = [
            models.Index(fields=["approval_status", "submitted_at"], name="shop_status_submitted_idx"),
        ]

    def __str__(self):
        return self.name
