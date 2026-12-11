from django.core.validators import RegexValidator

gst_number_validator = RegexValidator(
    regex=r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$",
    message="Enter a valid 15-character GST number.",
)

postal_code_validator = RegexValidator(
    regex=r"^[A-Za-z0-9][A-Za-z0-9 -]{2,9}$",
    message="Enter a valid postal code.",
)

country_code_validator = RegexValidator(
    regex=r"^[A-Z]{2}$",
    message="Enter a two-letter ISO country code.",
)
