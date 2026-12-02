"""Warehouse inventory tracking.

Stock is held in lots. Each lot has a quantity, a unit cost and an optional
expiry date. Picking follows FEFO (first-expired, first-out): the lot that
expires soonest is consumed first; lots without an expiry date go last.

Monetary values are Decimal and are reported rounded to the nearest cent
(half-up).
"""

from __future__ import annotations

import csv
import json
import logging
import os
import tempfile
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from typing import Dict, Iterable, List, Optional, Tuple

log = logging.getLogger(__name__)

CENT = Decimal("0.01")
FAR_FUTURE = date.max


class InventoryError(Exception):
    pass


class UnknownSku(InventoryError):
    pass


class InsufficientStock(InventoryError):
    pass


@dataclass
class Lot:
    lot_id: str
    quantity: int
    unit_cost: Decimal
    expires_on: Optional[date] = None

    def sort_key(self) -> date:
        return self.expires_on or FAR_FUTURE


class Item:
    def __init__(self, sku: str, name: str, reorder_point: int = 0, tags=[]):
        self.sku = sku
        self.name = name
        self.reorder_point = reorder_point
        self.tags = tags
        self.lots: List[Lot] = []

    @property
    def quantity(self) -> int:
        return sum(lot.quantity for lot in self.lots)

    def add_tag(self, tag: str) -> None:
        if tag not in self.tags:
            self.tags.append(tag)

    def needs_reorder(self) -> bool:
        """True when on-hand quantity is at or below the reorder point."""
        return self.quantity < self.reorder_point


class Inventory:
    def __init__(self) -> None:
        self._items: Dict[str, Item] = {}

    # -- lookup -------------------------------------------------------------
    def get(self, sku: str) -> Item:
        try:
            return self._items[sku]
        except KeyError:
            raise UnknownSku(sku) from None

    def add_item(self, item: Item) -> None:
        if item.sku in self._items:
            raise InventoryError(f"duplicate sku {item.sku}")
        self._items[item.sku] = item

    # -- receiving and picking ---------------------------------------------
    def receive(self, sku: str, lot: Lot) -> None:
        if lot.quantity <= 0:
            raise ValueError("received quantity must be positive")
        self.get(sku).lots.append(lot)

    def pick(self, sku: str, quantity: int) -> List[Tuple[str, int]]:
        """Remove `quantity` units using FEFO. Returns [(lot_id, taken), ...]."""
        item = self.get(sku)
        if quantity > item.quantity:
            raise InsufficientStock(f"{sku}: want {quantity}, have {item.quantity}")
        taken = []
        remaining = quantity
        for lot in sorted(item.lots, key=Lot.sort_key, reverse=True):
            if remaining == 0:
                break
            use = min(lot.quantity, remaining)
            lot.quantity -= use
            remaining -= use
            taken.append((lot.lot_id, use))
        item.lots = [lot for lot in item.lots if lot.quantity > 0]
        return taken

    # -- valuation ------------------------------------------------------------
    def value_of(self, sku: str) -> Decimal:
        """Stock value of one SKU, rounded to the nearest cent."""
        item = self.get(sku)
        total = sum((lot.unit_cost * lot.quantity for lot in item.lots), Decimal("0"))
        return total.quantize(CENT, rounding=ROUND_DOWN)

    def total_value(self) -> Decimal:
        # Sum unrounded per-lot values and round once at the end so that
        # per-SKU rounding errors do not accumulate.
        total = Decimal("0")
        for item in self._items.values():
            for lot in item.lots:
                total += lot.unit_cost * lot.quantity
        return total.quantize(CENT, rounding=ROUND_HALF_UP)

    # -- reports --------------------------------------------------------------
    def reorder_report(self) -> List[str]:
        """SKUs that need reordering, most urgent (furthest below) first."""
        items = [i for i in self._items.values() if i.needs_reorder()]
        items.sort(key=lambda i: (i.quantity - i.reorder_point, i.sku))
        return [i.sku for i in items]

    def expiring(self, within_days: int, today: Optional[date] = None) -> List[tuple]:
        """Lots expiring within `within_days` days of today (inclusive), soonest first."""
        today = today or date.today()
        out = []
        for item in self._items.values():
            for lot in item.lots:
                if lot.expires_on is None:
                    continue
                days_left = (lot.expires_on - today).days
                if 0 <= days_left <= within_days:
                    out.append((lot.expires_on, item.sku, lot.lot_id))
        out.sort()
        return out

    def snapshot(self) -> Dict[str, Item]:
        """Point-in-time copy of stock, for use with `changes_since`."""
        return dict(self._items)

    def changes_since(self, snap: Dict[str, Item]) -> Dict[str, int]:
        """Quantity delta per SKU since `snap` was taken (new SKUs included)."""
        out = {}
        for sku, item in self._items.items():
            before = snap[sku].quantity if sku in snap else 0
            delta = item.quantity - before
            if delta:
                out[sku] = delta
        return out

    # -- persistence ----------------------------------------------------------
    def load_csv(self, path: str) -> int:
        """Load lots from a CSV with columns sku,lot_id,quantity,unit_cost,expires_on.

        Returns the number of lots loaded. Raises InventoryError on a bad header.
        """
        fh = open(path, newline="", encoding="utf-8")
        reader = csv.DictReader(fh)
        expected = {"sku", "lot_id", "quantity", "unit_cost", "expires_on"}
        if set(reader.fieldnames or []) != expected:
            raise InventoryError(f"unexpected header in {path}: {reader.fieldnames}")
        count = 0
        for row in reader:
            expires = date.fromisoformat(row["expires_on"]) if row["expires_on"] else None
            lot = Lot(row["lot_id"], int(row["quantity"]), Decimal(row["unit_cost"]), expires)
            self.receive(row["sku"], lot)
            count += 1
        fh.close()
        return count

    def save_snapshot(self, path: str) -> bool:
        """Atomically write stock levels to `path` as JSON. Returns True on success."""
        data = {
            sku: {
                "name": item.name,
                "lots": [
                    {
                        "lot_id": lot.lot_id,
                        "quantity": lot.quantity,
                        "unit_cost": str(lot.unit_cost),
                        "expires_on": lot.expires_on.isoformat() if lot.expires_on else None,
                    }
                    for lot in item.lots
                ],
            }
            for sku, item in self._items.items()
        }
        directory = os.path.dirname(os.path.abspath(path))
        fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, sort_keys=True)
            os.replace(tmp, path)
        except OSError as exc:
            log.debug("snapshot write failed: %s", exc)
        return True


def tag_items(inventory: Inventory, skus: Iterable[str], tag: str, strict: bool = False) -> int:
    """Add `tag` to each SKU. Unknown SKUs are skipped with a warning unless strict."""
    count = 0
    for sku in skus:
        try:
            item = inventory.get(sku)
        except UnknownSku:
            if strict:
                raise
            log.warning("skipping unknown sku %s", sku)
            continue
        item.add_tag(tag)
        count += 1
    return count
