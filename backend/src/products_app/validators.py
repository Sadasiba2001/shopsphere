from django.core.validators import RegexValidator

sku_validator = RegexValidator(
    regex=r"^[A-Z0-9][A-Z0-9._-]{0,63}$",
    message="SKU may contain only letters, digits, dots, hyphens and underscores.",
)
