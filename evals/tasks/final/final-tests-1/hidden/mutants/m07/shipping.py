"""Parcel shipping quotes. See SPEC.md for the business rules."""

from decimal import ROUND_CEILING, ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal
from typing import Sequence, Union

Number = Union[int, float, Decimal]

VOLUMETRIC_DIVISOR = Decimal(5000)
STEP_KG = Decimal("0.5")
MAX_BILLABLE_KG = Decimal(30)
FREE_SHIPPING_THRESHOLD = Decimal("50.00")
EXPRESS_SURCHARGE = Decimal("0.35")
CENT = Decimal("0.01")

RATES = {
    "domestic": (Decimal("4.90"), Decimal("0.80")),
    "eu": (Decimal("9.50"), Decimal("1.60")),
    "world": (Decimal("19.00"), Decimal("3.20")),
}
EXPRESS_ZONES = {"domestic", "eu"}


def _dec(x: Number) -> Decimal:
    if isinstance(x, Decimal):
        return x
    if isinstance(x, float):
        return Decimal(repr(x))
    return Decimal(x)


def billable_weight(weight_kg: Number, dims_cm: Sequence[Number]) -> Decimal:
    weight = _dec(weight_kg)
    if weight <= 0:
        raise ValueError("weight must be positive")
    if len(dims_cm) != 3:
        raise ValueError("dims_cm must have three values")
    length, width, height = (_dec(d) for d in dims_cm)
    if min(length, width, height) <= 0:
        raise ValueError("dimensions must be positive")
    volumetric = length * width * height / VOLUMETRIC_DIVISOR
    raw = max(weight, volumetric)
    steps = (raw / STEP_KG).to_integral_value(rounding=ROUND_CEILING)
    return steps * STEP_KG


def quote(
    weight_kg: Number,
    dims_cm: Sequence[Number],
    zone: str,
    subtotal: Number,
    express: bool = False,
) -> Decimal:
    if zone not in RATES:
        raise ValueError(f"unknown zone {zone!r}")
    subtotal_d = _dec(subtotal)
    if subtotal_d < 0:
        raise ValueError("subtotal must not be negative")
    if express and zone not in EXPRESS_ZONES:
        raise ValueError(f"express not available for {zone}")

    billable = billable_weight(weight_kg, dims_cm)
    if billable > MAX_BILLABLE_KG:
        raise ValueError("parcel too heavy")

    if zone == "domestic" and not express and subtotal_d >= FREE_SHIPPING_THRESHOLD:
        return Decimal("0.00")

    base, step = RATES[zone]
    extra_steps = max(Decimal(0), (billable - 1) / STEP_KG)
    price = base + step * extra_steps
    if express:
        price = price * (1 + EXPRESS_SURCHARGE)
    return price.quantize(CENT, rounding=ROUND_HALF_EVEN)
