"""Causal exits on an explicitly supplied calendar, with visible open liabilities."""
from __future__ import annotations

import numpy as np


def exit_start(name, indices, liquidate, liquidation_starts):
    """The caller supplies any settlement bars; never inspect or append future data."""
    if liquidation_starts is not None and name in liquidation_starts:
        if not liquidate:
            raise ValueError('A liquidation start requires liquidate=True')
        requested = liquidation_starts[name]
        matches = np.flatnonzero(indices == requested)
        if len(matches) != 1:
            raise ValueError('Liquidation start must be an index inside its segment')
        return int(matches[0])
    return len(indices) - 1 if liquidate else len(indices)


def close_available(positions, cash, tradeable, fee):
    """Fill independent close orders; a missing open leaves the position untouched."""
    closing = (np.abs(positions) > 1e-12) & tradeable
    traded = float(np.abs(positions[closing]).sum())
    paid = fee * traded
    cash += float(positions[closing].sum()) - paid
    positions[closing] = 0.
    return positions, cash, paid, traded


def terminal_state(name, date, names, positions, cash, requested):
    holdings = {str(names[j]): float(positions[j])
                for j in np.flatnonzero(np.abs(positions) > 1e-12)}
    return dict(block=name, time=str(date), cash=float(cash),
                equity=float(cash + positions.sum()), holdings=holdings,
                liquidation_requested=bool(requested),
                liquidation_complete=bool(requested and not holdings),
                pending_exit_symbols=sorted(holdings) if requested else [],
                unresolved_gross_notional=float(np.abs(positions).sum()) if requested else 0.)
