import re

INDIA = "IN"
COUNTRY_CODE_PATTERN = re.compile(r"^[A-Z]{2}$")
INDIAN_POSTAL_CODE_PATTERN = re.compile(r"^[1-9][0-9]{5}$")
POSTAL_CODE_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9 -]{1,8}[A-Z0-9]$")

INVALID_COUNTRY_MESSAGE = "Enter a two-letter country code, for example IN."
INVALID_INDIAN_POSTAL_CODE_MESSAGE = "Enter a valid 6-digit PIN code."
INVALID_POSTAL_CODE_MESSAGE = "Enter a valid postal code: 3 to 10 letters, digits, spaces or hyphens."


def is_valid_country(country):
    return bool(COUNTRY_CODE_PATTERN.match(country))


def postal_code_error(country, postal_code):
    if country == INDIA:
        return None if INDIAN_POSTAL_CODE_PATTERN.match(postal_code) else INVALID_INDIAN_POSTAL_CODE_MESSAGE
    return None if POSTAL_CODE_PATTERN.match(postal_code) else INVALID_POSTAL_CODE_MESSAGE
