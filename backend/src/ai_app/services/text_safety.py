import re
from decimal import Decimal, InvalidOperation

URL_PATTERN = re.compile(r"\b(?:https?://|www\.)\S+", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
PHONE_PATTERN = re.compile(r"(?<!\w)(?<!\d[.,])\+?\d(?:[\s-]?\d){9,13}(?!\w)(?![.,]\d)")
PRICE_PATTERN = re.compile(r"(?:₹|\bRs\.?|\bINR)\s?(\d[\d,]*(?:\.\d{1,2})?)", re.IGNORECASE)
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+")


def mask_contact_details(text):
    text = URL_PATTERN.sub("[link removed]", text)
    text = EMAIL_PATTERN.sub("[email removed]", text)
    return PHONE_PATTERN.sub("[phone removed]", text)


def clean_output(value):
    if isinstance(value, str):
        return mask_contact_details(value)
    if isinstance(value, list):
        return [clean_output(item) for item in value]
    if isinstance(value, dict):
        return {key: clean_output(item) for key, item in value.items()}
    return value


def mentioned_prices(text):
    prices = set()
    for match in PRICE_PATTERN.finditer(text):
        try:
            prices.add(Decimal(match.group(1).replace(",", "")).quantize(Decimal("0.01")))
        except InvalidOperation:
            continue
    return prices


def drop_sentences_with_unknown_prices(text, known_prices):
    allowed = {Decimal(price).quantize(Decimal("0.01")) for price in known_prices if price is not None}
    sentences = SENTENCE_BREAK.split(text.strip())
    kept = [sentence for sentence in sentences if mentioned_prices(sentence) <= allowed]
    return " ".join(kept).strip()
