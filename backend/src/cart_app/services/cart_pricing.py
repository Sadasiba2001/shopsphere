from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

MONEY_STEP = Decimal("0.01")
ZERO = Decimal("0")


class LineStatus:
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    OPTION_UNAVAILABLE = "OPTION_UNAVAILABLE"
    INSUFFICIENT_STOCK = "INSUFFICIENT_STOCK"


LINE_PROBLEMS = {
    LineStatus.UNAVAILABLE: "This product is no longer available.",
    LineStatus.OPTION_UNAVAILABLE: "Choose an available size or colour on the product page.",
    LineStatus.INSUFFICIENT_STOCK: "Not enough stock available.",
}


def money(amount):
    return Decimal(amount).quantize(MONEY_STEP, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class CartLine:
    item: object
    status: str
    original_unit_price: Decimal
    unit_price: Decimal
    discount: Decimal
    item_total: Decimal

    @property
    def id(self):
        return self.item.id

    @property
    def product(self):
        return self.item.product

    @property
    def variant(self):
        return self.item.variant

    @property
    def quantity(self):
        return self.item.quantity

    @property
    def is_available(self):
        return self.status == LineStatus.AVAILABLE

    @property
    def problem(self):
        return LINE_PROBLEMS.get(self.status)


@dataclass(frozen=True)
class CartSummary:
    lines: list
    item_count: int
    subtotal: Decimal
    discount_total: Decimal
    delivery_charge: Decimal
    total: Decimal

    @property
    def has_issues(self):
        return any(not line.is_available for line in self.lines)

    @property
    def problems(self):
        return {str(line.id): [line.problem] for line in self.lines if not line.is_available}


def price_line(item, status):
    product = item.product
    original_unit_price = money(product.price)
    unit_price = money(product.discount_price if product.discount_price is not None else product.price)
    return CartLine(
        item=item,
        status=status,
        original_unit_price=original_unit_price,
        unit_price=unit_price,
        discount=money((original_unit_price - unit_price) * item.quantity),
        item_total=money(unit_price * item.quantity),
    )


def summarize(lines, delivery_charge_for):
    counted = [line for line in lines if line.is_available]
    subtotal = money(sum((line.original_unit_price * line.quantity for line in counted), ZERO))
    discount_total = money(sum((line.discount for line in counted), ZERO))
    items_total = money(subtotal - discount_total)
    delivery_charge = money(delivery_charge_for(items_total) if counted else ZERO)
    return CartSummary(
        lines=lines,
        item_count=sum(line.quantity for line in counted),
        subtotal=subtotal,
        discount_total=discount_total,
        delivery_charge=delivery_charge,
        total=money(items_total + delivery_charge),
    )
