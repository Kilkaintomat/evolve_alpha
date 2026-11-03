"""Example extension: add a cash costs metric without editing the UI.

The optional input column ``cost`` is total supplied costs / NAV before each bar
(for example commissions plus borrow fees). If an adapter does not supply costs
on every bar, this metric is unknown, not zero.
Start the dashboard with the plugin option documented in the Alpha View README.
"""

from .metrics import register_metric


def total_costs(rows, context):
    """Sum all supplied per-bar costs in the currency of initial capital."""
    prior_nav = context["initial_capital"]
    costs = 0.0
    if not rows:
        return None
    for row in rows:
        if row.get("cost") is None:
            return None
        costs += row["cost"] * prior_nav
        prior_nav *= 1.0 + row["net_return"]
    return costs


def register():
    register_metric("costs_total", "Издержки", "money", total_costs)
