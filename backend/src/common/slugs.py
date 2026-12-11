from django.utils.text import slugify


def generate_unique_slug(text, slug_exists, max_length, default, reserved=frozenset()):
    base_slug = slugify(text)[:max_length].strip("-") or default
    candidate_slug = base_slug
    suffix = 2
    while candidate_slug in reserved or slug_exists(candidate_slug):
        candidate_slug = f"{base_slug}-{suffix}"
        suffix += 1
    return candidate_slug
