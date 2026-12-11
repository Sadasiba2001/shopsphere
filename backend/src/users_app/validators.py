from django.core.validators import RegexValidator

phone_number_validator = RegexValidator(
    regex=r"^\+?[0-9]{7,14}$",
    message="Enter a valid phone number: 7 to 14 digits with an optional leading +.",
)
