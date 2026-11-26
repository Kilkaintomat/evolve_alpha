"""Validate a corporate-actions-v1 accounting snapshot and schedule Moscow postings."""
from bisect import bisect_left
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext
import re

import pandas as pd

MOSCOW = "Europe/Moscow"
MODEL = "minute-close-independent-pov-ca-v1"
SCHEMA = "corporate-actions-v1"
FACTOR = Decimal("0.87")
COMMON = {"event_id", "revision", "symbol", "type", "available_at"}
DIVIDEND = {"ex_date", "pay_date", "amount_per_share", "currency", "share_basis"}
SPLIT = {"effective_date", "new_shares", "old_shares"}


def parse_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(f"Expected YYYY-MM-DD, got {value!r}")
    return date.fromisoformat(value)


def postings(snapshot, lots, sessions):
    if (not isinstance(snapshot, dict) or set(snapshot) != {"schema", "events"}
            or snapshot["schema"] != SCHEMA or not isinstance(snapshot["events"], list)):
        raise ValueError(f"Expected {SCHEMA} snapshot with events array")
    opens = {}
    for session in sessions:
        start = session.left.tz_convert(MOSCOW)
        if start.date() != session.right.tz_convert(MOSCOW).date():
            raise ValueError("Corporate actions require same-day Moscow sessions")
        opens.setdefault(start.date(), start)
    dates = sorted(opens)
    actions, payments = defaultdict(list), defaultdict(list)
    ids, splits = {}, set()
    for event in snapshot["events"]:
        if not isinstance(event, dict) or event.get("type") not in ("split", "dividend"):
            raise ValueError("Unknown corporate action type")
        split = event["type"] == "split"
        if set(event) != COMMON | (SPLIT if split else DIVIDEND):
            raise ValueError(f"Unexpected fields for {event.get('event_id')}")
        key, symbol = event["event_id"], event["symbol"]
        if (not isinstance(key, str) or not key.strip() or not isinstance(symbol, str) or symbol not in lots
                or type(event["revision"]) is not int or event["revision"] <= 0):
            raise ValueError(f"Invalid event identity, revision or symbol: {key!r}")
        stamp = event["available_at"]
        if not isinstance(stamp, str) or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", stamp):
            raise ValueError(f"{key}: available_at requires a timestamp with UTC offset")
        datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        day = parse_date(event["effective_date" if split else "ex_date"])
        if day not in opens:
            raise ValueError(f"{key}: {day} outside the configured trading dates")
        if split:
            if any(type(event[k]) is not int or event[k] <= 0 for k in ("new_shares", "old_shares")):
                raise ValueError(f"{key}: expected positive integer split ratio")
        else:
            amount = event["amount_per_share"]
            if (event["currency"] != "RUB" or event["share_basis"] not in ("pre_split", "post_split")
                    or not isinstance(amount, str) or not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", amount)
                    or Decimal(amount) <= 0):
                raise ValueError(f"{key}: invalid dividend amount, currency or basis")
            pay = parse_date(event["pay_date"])
            if pay < day:
                raise ValueError(f"{key}: payment precedes ex-date")
        if key in ids:
            if event != ids[key]:
                raise ValueError(f"Conflicting revisions or values for {key}")
            continue
        ids[key] = event
        if split:
            if (symbol, day) in splits:
                raise ValueError(f"Multiple splits for {symbol} on {day}")
            splits.add((symbol, day))
        else:
            i = bisect_left(dates, pay)
            if i < len(dates):
                payments[opens[dates[i]]].append(event)
        actions[opens[day].normalize()].append(event)
    for batch in actions.values():
        batch.sort(key=lambda e: (e["type"] != "split", e["event_id"]))
    for batch in payments.values():
        batch.sort(key=lambda e: e["event_id"])
    return actions, payments


def scaled(quantity, event, lot):
    result, fraction = divmod(quantity * event["new_shares"], event["old_shares"])
    if fraction or result % lot or not -(2**63) <= result < 2**63:
        raise ValueError(f"{event['event_id']} {event['symbol']}: split yields fractional, off-lot or overflowing shares")
    return result


def entitlement(shares, event):
    amount = Decimal(event["amount_per_share"])
    with localcontext() as ctx:
        ctx.prec = max(ctx.prec, len(amount.as_tuple().digits) + len(str(abs(shares))) + 6)
        return (shares * amount * FACTOR).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


class EventBook:
    def __init__(self):
        self.pending = {}
        self.stale = set()
        self.journal = []

    def post(self, now, batch, payments, shares, targets, prices, lots):
        previous = shares.copy()
        # Check the entire batch before mutating the account or an inherited request.
        split_positions, split_targets = {}, {}
        for event in batch:
            if event["type"] == "split":
                symbol = event["symbol"]
                split_positions[symbol] = scaled(previous[symbol], event, lots[symbol])
                if targets is not None:
                    split_targets[symbol] = scaled(targets[symbol], event, lots[symbol])
        for event in batch:
            key, symbol = event["event_id"], event["symbol"]
            if event["type"] == "split":
                q = split_positions[symbol]
                if targets is not None:
                    targets[symbol] = split_targets[symbol]
                shares[symbol] = q
                if symbol in prices:
                    prices[symbol] *= event["old_shares"] / event["new_shares"]
                self.journal.append((now, key, symbol, "split", previous[symbol], q, 0., 0.))
            else:
                basis = previous[symbol] if event["share_basis"] == "pre_split" else shares[symbol]
                amount = entitlement(basis, event)
                self.pending[key] = amount
                if basis:
                    self.stale.add(symbol)
                self.journal.append((now, key, symbol, "entitlement", basis, shares[symbol], float(amount), 0.))
        cash_delta = Decimal(0)
        for event in payments:
            key, symbol = event["event_id"], event["symbol"]
            amount = self.pending.pop(key)
            cash_delta += amount
            self.journal.append((now, key, symbol, "payment", None, shares[symbol], -float(amount), float(amount)))
        return float(cash_delta)
