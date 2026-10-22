"""Hourly reversal conditioned on the published trade flow."""
def entrypoint(panel):
    close = panel["close"].unstack("secid")
    opening = panel["open"].unstack("secid")
    flow = panel["nhf_trades_flow_imbalance"].unstack("secid")
    return -(close / opening - 1) * (1 - flow.abs()).where(flow.notna())
