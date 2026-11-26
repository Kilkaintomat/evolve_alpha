"""Windowed component evidence shared by the adapters and the portable report."""

import csv
import math
from statistics import median, stdev

from .common import numeric, ratio

ROLES = ("train", "val", "oos")
COMPONENT_METRICS = {
    "fitness",
    "sharpe_0",
    "sortino_0",
    "return_pct",
    "max_drawdown_cref_pct",
    "drawdown_depth_pct",
    "rank_ic",
    "ic",
    "icir",
    "calmar",
    "candle_dd_pct_cref",
    "rank_icir",
    "turnover_annual",
    "pnl_per_turn_bps",
    "pnl_per_turn_normalized_bps",
    "calmar_linear",
    "cagr_nav_pct",
}
ALPHA_FIELDS = {
    "fitness": ("fitness", 1),
    "net_pnl": ("return_pct", 100),
    "max_drawdown": ("drawdown_depth_pct", 100),
    "mdd": ("drawdown_depth_pct", 100),
    "sharpe": ("sharpe_0", 1),
    "sortino": ("sortino_0", 1),
    "rank_ic": ("rank_ic", 1),
    "ic": ("ic", 1),
    "icir": ("icir", 1),
    "calmar": ("calmar", 1),
    "rank_icir": ("rank_icir", 1),
    "turnover_ann": ("turnover_annual", 1),
}


def alpha_window(native):
    metrics = {
        dst: scale * numeric(native[key])
        for key, (dst, scale) in ALPHA_FIELDS.items()
        if numeric(native.get(key)) is not None
    }
    if "drawdown_depth_pct" in metrics:
        metrics["drawdown_depth_pct"] = abs(metrics["drawdown_depth_pct"])
    if all(
        numeric(native.get(k)) is not None
        for k in ("long_ann", "short_ann", "fee_drag_ann", "turnover_ann")
    ):
        metrics["pnl_per_turn_normalized_bps"] = ratio(
            10000 * (native["long_ann"] + native["short_ann"] - native["fee_drag_ann"]),
            native["turnover_ann"],
        )
    return metrics


def book_fitness(spec, values):
    if spec.get("objective") in ("net_sharpe", "net_sharpe_turnover"):
        sharpe, turn, penalty = (
            numeric(v)
            for v in (
                values.get("sharpe"),
                values.get("turnover_ann"),
                spec.get("turnover_penalty"),
            )
        )
        if (
            None not in (sharpe, turn, penalty)
            and turn >= 0
            and values.get("n_bars", 0) >= 30
        ):
            return sharpe - penalty * turn


def clipped_sharpe(increments, capital):
    """Native pair sharpe_clip on daily % of Cref; MAD uses nonzero sessions."""
    x = [100 * v / capital for v in increments]
    nz = [v for v in x if v]
    center = median(nz) if nz else 0
    scale = 1.4826 * median(abs(v - center) for v in nz) if nz else 0
    limit = 3 * (scale or 1e-9)
    c = [max(-limit, min(limit, v)) for v in x]
    sd = stdev(c) if len(c) > 1 else 0
    return math.sqrt(252) * sum(c) / len(c) / sd if sd > 1e-12 else -9.0


def upgrade(doc):
    """Read earlier portable snapshots without turning unscoped metrics into test results."""
    sel = doc["selection"]
    for row in sel.get("candidates", []):
        if "windows" in row:
            continue
        raw = row.get("native_metrics", {})
        windows = row["windows"] = {}
        if doc["project"] == "evolve_alpha":
            windows["train"] = alpha_window(raw)
            gate = raw.get("stage2", {})
            if gate.get("source") in ("seed", "evolved"):
                row.setdefault("origin", gate["source"])
            windows["val"] = {
                dst: numeric(gate[key])
                for key, dst in [
                    ("rank_ic_val", "rank_ic"),
                    ("rank_icir_val", "rank_icir"),
                ]
                if numeric(gate.get(key)) is not None
            }
        elif doc["project"] == "evolve_strategies":
            for role in ROLES:
                for prefix in ("selection.", ""):
                    for key, dst, scale in [
                        ("pnl_pct_cref", "return_pct", 1),
                        ("net_pnl_portfolio", "return_pct", 100),
                        ("calmar", "calmar_linear", 1),
                        ("fitness", "fitness", 1),
                    ]:
                        v = numeric(raw.get(f"{prefix}{role}_{key}"))
                        if v is not None:
                            windows.setdefault(role, {})[dst] = v
            if raw.get("children.search_fitness") is not None:
                windows.setdefault("train", {})["fitness"] = numeric(
                    raw["children.search_fitness"]
                )
        elif doc["project"] == "alpha-factory" and "/IS-" in row["id"]:
            windows["train"] = {
                k: v
                for k, v in raw.items()
                if isinstance(v, (float, int)) and not isinstance(v, bool)
            }


def records(doc):
    selection = doc["selection"]
    candidates = {c["id"]: c for c in selection.get("candidates", [])}
    entity = doc["entity"]
    single_object = entity.get("kind") and entity["kind"] not in (
        "portfolio",
        "ensemble",
        "basket",
        "pool",
        "group",
        "group_mean",
        "benchmark",
    )
    if single_object and entity.get("id"):
        primary = candidates.get(entity["id"], {}).copy()
        windows = dict(primary.get("windows", {}))
        for w in doc["windows"]:
            if w["role"] in ROLES:
                windows[w["role"]] = {
                    **windows.get(w["role"], {}),
                    **{
                        k: v
                        for k, v in w["metrics"].items()
                        if isinstance(v, (int, float))
                        and not isinstance(v, bool)
                        and (
                            doc.get("project")
                            not in {"evolve_strategies", "evolve_alpha"}
                            or k in COMPONENT_METRICS
                        )
                    },
                }
        primary["windows"] = windows
        candidates[entity["id"]] = primary
    listed = selection.get("selected_ids") or []
    members = selection.get("portfolio_ids")
    for ident in dict.fromkeys([*(members or []), *listed, *candidates]):
        c = candidates.get(ident, {})
        windows = c.get("windows") or {}
        yield dict(
            id=ident,
            epoch=c.get("epoch"),
            origin=c.get("origin"),
            member=ident in members if members is not None else None,
            selected=ident in listed,
            window_sources=c.get("window_sources", {}),
            windows=windows,
        )


def origin_note(doc):
    members = doc["selection"].get("portfolio_ids")
    if members is None:
        return ""
    candidates = {r["id"]: r for r in doc["selection"].get("candidates", [])}
    origins = [candidates.get(i, {}).get("origin") for i in members]
    new, seeds = origins.count("evolved"), origins.count("seed")
    scope = doc["selection"].get("membership_note", "Итоговый состав")
    return f"{scope} — {len(members)}. Новых — {new}, из стартового пула — {seeds}, происхождение не записано — {len(members) - new - seeds}."


def write_csv(doc, path):
    rows = list(records(doc))
    if not rows:
        return
    keys = sorted({k for r in rows for m in r["windows"].values() for k in m})
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "id",
                "epoch",
                "origin",
                "portfolio_member",
                "selected",
                "window",
                "source",
                *keys,
            ]
        )
        for r in rows:
            for role in ROLES:
                m = r["windows"].get(role, {})
                writer.writerow(
                    [
                        r["id"],
                        r["epoch"],
                        r["origin"],
                        r["member"],
                        r["selected"],
                        role,
                        r["window_sources"].get(role),
                        *(m.get(k) for k in keys),
                    ]
                )
