"""Persistence of already published signed trade flow."""
def entrypoint(panel):
    flow = panel["nhf_trades_flow_imbalance"].unstack("secid")
    return flow.ewm(span=6, min_periods=3).mean().where(flow.notna())
