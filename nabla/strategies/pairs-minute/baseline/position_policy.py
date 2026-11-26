"""Convert a CHMF/NLMK regime and contemporaneous execution feedback to shares."""
import math


def decide(mode, previous_mode, reentry, loss_triggered):
    if (loss_triggered or (abs(previous_mode) == 2 and abs(mode - previous_mode) in (2, 3))
            or (reentry == 1 and previous_mode == 0 and abs(mode) != 2)):
        return "close"
    same_sign = (mode > 0) - (mode < 0) == (previous_mode > 0) - (previous_mode < 0)
    if (abs(mode) == 2 and mode != previous_mode) or (reentry == 1 and same_sign):
        return "enter"
    return "hold"


def target_shares(action, mode, notional, holdings, lots, prices):
    """Called after available fills on the cancelled order have been booked."""
    if action == "close":
        return (0, 0)
    if action != "enter":
        raise ValueError("Sizing requires an entry or close decision")
    direction = (mode > 0) - (mode < 0)
    targets = []
    for side, held, lot, price in zip((-direction, direction), holdings, lots, prices, strict=True):
        delta = (side * notional - held * lot * price) / (lot * price)
        if not math.isfinite(delta) or abs(delta) > (2**53 - 1) / lot:
            raise ValueError("Order outside exact integer range")
        targets.append((held + math.trunc(delta)) * lot)
    return tuple(targets)
