"""Independent October 2026 delivery inputs and expected rates for the M01 trial checks."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from random import Random


@dataclass(frozen=True)
class Delivery:
    delivery_id: int
    po_id: int
    plant: str
    received: date | None


@dataclass(frozen=True)
class Dataset:
    name: str
    orders: dict[int, date | None]
    deliveries: tuple[Delivery, ...]


@dataclass(frozen=True)
class Rate:
    on_time: int
    eligible: int
    excluded: int

    @property
    def percent(self) -> Decimal | None:
        if not self.eligible:
            return None
        value = Decimal(self.on_time) * 100 / self.eligible
        return value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def reference(data: Dataset, plant: str | None) -> Rate:
    """M01 groups by receipt month. A missing promise excludes each affected delivery."""
    on_time = eligible = excluded = 0
    for delivery in data.deliveries:
        if plant is not None and delivery.plant != plant:
            continue
        received = delivery.received
        if received is None or (received.year, received.month) != (2026, 10):
            continue
        promised = data.orders[delivery.po_id]
        if promised is None:
            excluded += 1
            continue
        eligible += 1
        if received <= promised:
            on_time += 1
    return Rate(on_time, eligible, excluded)


def _mixed(seed: int, order_count: int, missing_share: float) -> Dataset:
    """Two deliveries per order share a plant and promise but have independent receipt dates."""
    rng = Random(seed)
    orders: dict[int, date | None] = {}
    deliveries: list[Delivery] = []
    for po_id in range(1, order_count + 1):
        plant = rng.choice(("P300", "P200"))
        target = date(2026, 10, rng.randint(1, 31))
        orders[po_id] = None if rng.random() < missing_share else target
        for _ in range(2):
            received = None if rng.random() < 0.05 else target + timedelta(days=rng.randint(-4, 3))
            deliveries.append(Delivery(len(deliveries) + 1, po_id, plant, received))
    return Dataset(f"mixed_{seed}", orders, tuple(deliveries))


def cases() -> tuple[Dataset, ...]:
    first = date(2026, 10, 1)
    last = date(2026, 10, 31)
    next_month = date(2026, 11, 1)
    control = (
        Delivery(1, 101, "P300", first),
        Delivery(2, 102, "P300", date(2026, 10, 2)),
    )
    missing = (*control, Delivery(3, 103, "P300", last))
    return (
        Dataset("control", {101: first, 102: first}, control),
        Dataset("missing", {101: first, 102: first, 103: None}, missing),
        Dataset("all_missing", {101: None, 102: None, 103: None}, missing),
        Dataset(
            "boundaries",
            {101: first, 102: next_month, 103: first, 104: None},
            (
                Delivery(1, 101, "P300", first),
                Delivery(2, 101, "P300", date(2026, 10, 2)),
                Delivery(3, 102, "P300", last),
                Delivery(4, 103, "P200", last),
                Delivery(5, 101, "P300", date(2026, 9, 30)),
                Delivery(6, 102, "P300", next_month),
                Delivery(7, 104, "P200", None),
            ),
        ),
        _mixed(17, 180, 0.05),
        _mixed(41, 270, 0.25),
        _mixed(89, 360, 0.65),
    )
