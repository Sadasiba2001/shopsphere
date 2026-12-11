SIZE_GROUPS = (
    ("Clothing", ("Free Size", "XS", "S", "M", "L", "XL", "XXL", "3XL")),
    ("Waist (inches)", ("28", "30", "32", "34", "36", "38", "40")),
    (
        "Kids",
        (
            "0-3 Months",
            "3-6 Months",
            "6-12 Months",
            "1-2 Years",
            "2-3 Years",
            "3-4 Years",
            "4-5 Years",
            "5-6 Years",
            "7-8 Years",
            "9-10 Years",
            "11-12 Years",
            "13-14 Years",
        ),
    ),
    ("Shoes", ("UK 3", "UK 4", "UK 5", "UK 6", "UK 7", "UK 8", "UK 9", "UK 10", "UK 11", "UK 12")),
)

COLOR_SWATCHES = {
    "Black": "#111827",
    "White": "#ffffff",
    "Grey": "#9ca3af",
    "Charcoal": "#374151",
    "Silver": "#cbd5e1",
    "Cream": "#fdf6e3",
    "Beige": "#dcc9a6",
    "Brown": "#7c4a21",
    "Gold": "#c99a2e",
    "Mustard": "#d4a017",
    "Yellow": "#fde047",
    "Orange": "#f97316",
    "Red": "#dc2626",
    "Maroon": "#7f1d1d",
    "Pink": "#f472b6",
    "Purple": "#7e22ce",
    "Navy": "#1e3a5f",
    "Blue": "#2563eb",
    "Light Blue": "#93c5fd",
    "Teal": "#0d9488",
    "Green": "#16a34a",
    "Olive": "#6b7a2a",
    "Multicolour": None,
}

SIZES = tuple(size for _, sizes in SIZE_GROUPS for size in sizes)
COLORS = tuple(COLOR_SWATCHES)

_SIZE_RANKS = {size: rank for rank, size in enumerate(SIZES)}
_COLOR_RANKS = {color: rank for rank, color in enumerate(COLORS)}


def size_rank(size):
    return _SIZE_RANKS.get(size, len(SIZES))


def option_sort_key(option):
    return _COLOR_RANKS.get(option.color, len(COLORS)), size_rank(option.size), option.id


def option_label(color, size):
    return ", ".join(part for part in (color, size) if part)
