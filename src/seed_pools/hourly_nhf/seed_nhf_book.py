"""Published book imbalance, attenuated by completed-window spread."""
def entrypoint(panel):
    imbalance = panel["nhf_order_log_obi_mean"].unstack("secid")
    spread = panel["nhf_order_log_spread_mean"].unstack("secid")
    return imbalance.div(1 + spread.clip(lower=0)).where(imbalance.notna() & spread.notna())
