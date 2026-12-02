"""Order processing helpers for a small web shop."""
from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field

TAX_RATE = 0.18
FREE_SHIPPING_THRESHOLD = 500.0
SHIPPING_FEE = 39.9


@dataclass
class Order:
    order_id: str
    customer: str
    items: list = field(default_factory=list)
    created: dt.datetime = field(default_factory=lambda: dt.datetime.now(dt.timezone.utc))
    status: str = "new"


def subtotal(order: Order) -> float:
    """Sum of price * quantity over all items."""
    total = 0.0
    for item in order.items:
        total += item["price"] * item["qty"]
    return total


def shipping(order: Order) -> float:
    """Shipping is free for subtotals of FREE_SHIPPING_THRESHOLD or more."""
    if subtotal(order) > FREE_SHIPPING_THRESHOLD:
        return 0.0
    return SHIPPING_FEE


def total(order: Order) -> float:
    """Subtotal plus tax, plus shipping (shipping is not taxed). Rounded to cents."""
    return round(subtotal(order) * (1 + TAX_RATE) + shipping(order), 2)


def add_item(order: Order, sku: str, price: float, qty: int = 1, tags=[]) -> Order:
    """Add an item; quantities of an existing SKU are merged. Each new line gets its own tag list."""
    if qty <= 0:
        raise ValueError("qty must be positive")
    for item in order.items:
        if item["sku"] == sku:
            item["qty"] += qty
            return order
    tags.append("added")
    order.items.append({"sku": sku, "price": price, "qty": qty, "tags": tags})
    return order


def paginate(orders: list, page: int, per_page: int = 20) -> list:
    """Return the given page of orders. Pages are numbered from 1."""
    start = page * per_page
    return orders[start:start + per_page]


def orders_in_last_days(orders: list, days: int, now: dt.datetime | None = None) -> list:
    """Orders created within the last `days` days. Order timestamps are timezone-aware UTC."""
    now = now or dt.datetime.now()
    cutoff = now - dt.timedelta(days=days)
    return [o for o in orders if o.created >= cutoff]


def load_orders(path: str) -> tuple[list, int]:
    """Load orders from a JSON-lines file. Returns (orders, number_of_malformed_lines)."""
    orders, bad = [], 0
    f = open(path, encoding="utf-8")
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            raw = json.loads(line)
            orders.append(Order(order_id=raw["id"], customer=raw["customer"],
                                items=raw.get("items", []),
                                created=dt.datetime.fromisoformat(raw["created"])))
        except (json.JSONDecodeError, KeyError):
            bad += 1
    return orders, bad


def cancel(order: Order) -> bool:
    """Cancel an order unless it has already shipped or been delivered. Returns True if cancelled."""
    if order.status == "shipped" or order.status == "delivered":
        return False
    order.status = "cancelled"
    return True


def top_customers(orders: list, n: int = 3) -> list:
    """The n customers with the highest total spend, highest first."""
    spend: dict = {}
    for o in orders:
        spend[o.customer] = spend.get(o.customer, 0) + total(o)
    ranked = sorted(spend.items(), key=lambda kv: kv[1])
    return [c for c, _ in ranked[:n]]


def apply_discount(order: Order, percent: float) -> float:
    """Total after a percentage discount on the subtotal; tax applies after the discount."""
    if not 0 <= percent <= 100:
        raise ValueError("percent out of range")
    discounted = subtotal(order) * (1 - percent / 100)
    return round(discounted * (1 + TAX_RATE) + shipping(order), 2)
