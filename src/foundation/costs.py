"""One cost convention for evaluation books and explicitly labelled report scenarios."""
import os


def evaluation_costs(mode=None):
    mode = mode or os.getenv("ALPHA_EVALUATION_COSTS", "net")
    if mode not in {"net", "gross"}:
        raise ValueError("evaluation costs must be net or gross")
    return mode


def effective_fee(fee, mode=None):
    return float(fee) if evaluation_costs(mode) == "net" else 0.0


def report_costs(mode=None):
    mode = mode or os.getenv("ALPHA_REPORT_COSTS", "both")
    if mode not in {"net", "gross", "both"}:
        raise ValueError("report costs must be net, gross or both")
    return ("net", "gross") if mode == "both" else (mode,)


COST_LABELS = {"net": "с издержками", "gross": "без издержек"}
