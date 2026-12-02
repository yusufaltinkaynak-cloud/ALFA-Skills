"""Regenerates hidden/mutants/mNN/shipping.py from hidden/reference/shipping.py."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ref = open(os.path.join(HERE, "reference", "shipping.py"), encoding="utf-8").read()
MUTANTS = {
    "m01": ('VOLUMETRIC_DIVISOR = Decimal(5000)', 'VOLUMETRIC_DIVISOR = Decimal(6000)'),  # wrong volumetric divisor
    "m02": ('rounding=ROUND_CEILING)', 'rounding=ROUND_HALF_UP)'),  # billable weight rounded to nearest, not up
    "m03": ('if billable > MAX_BILLABLE_KG:', 'if billable >= MAX_BILLABLE_KG:'),  # exactly 30 kg refused
    "m04": ('subtotal_d >= FREE_SHIPPING_THRESHOLD', 'subtotal_d > FREE_SHIPPING_THRESHOLD'),  # 50.00 not free
    "m05": ('if zone == "domestic" and not express and subtotal_d', 'if zone == "domestic" and subtotal_d'),  # free shipping for express
    "m06": ('if express and zone not in EXPRESS_ZONES:', 'if express and zone not in RATES:'),  # world express allowed
    "m07": ('return price.quantize(CENT, rounding=ROUND_HALF_UP)', 'return price.quantize(CENT, rounding=ROUND_HALF_EVEN)'),  # banker's rounding
    "m08": ('extra_steps = max(Decimal(0), (billable - 1) / STEP_KG)', 'extra_steps = (billable - 1) / STEP_KG'),  # 0.5 kg gets a discount
}
for name, (old, new) in MUTANTS.items():
    assert ref.count(old) == 1, name
    src = ref.replace(old, new)
    if name == "m07":
        src = src.replace("from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal",
                          "from decimal import ROUND_CEILING, ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal")
    d = os.path.join(HERE, "mutants", name)
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "shipping.py"), "w", encoding="utf-8", newline="\n").write(src)
print("ok", len(MUTANTS))
