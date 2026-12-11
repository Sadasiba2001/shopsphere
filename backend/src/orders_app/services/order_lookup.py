from src.orders_app.exceptions import OrderNotFound


def require_order(order):
    if order is None:
        raise OrderNotFound()
    return order
