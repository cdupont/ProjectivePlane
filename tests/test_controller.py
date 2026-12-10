"""The controller's key -> point map."""

import pytest

from controller import key_points
from layout import ArcSlot, build

ORDERS = [2, 3, 5, 7]


@pytest.mark.parametrize("n", ORDERS)
def test_key_order(n):
    _, layout = build(n)
    keyed = [layout.slot_of(p) for p in key_points(layout)]
    assert keyed == [ArcSlot(m) for m in range(n)] + [ArcSlot(None)]
