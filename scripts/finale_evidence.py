"""Final publication of frozen starting pools and windowed component measurements."""

import ast
import hashlib
import json
import os
import tempfile
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd


def _formula(code):
    tree = ast.parse(code)
    if ast.get_docstring(tree) is not None:
        tree.body.pop(0)
    return ast.dump(tree)


def seed_admission(run, argv, stage2, archive, gates):
    """Run exactly the same Stage 2 call with the original candidate family only."""
    seeds = sorted(
        p for p in (run / "initial_seeds").glob("*.py") if not p.name.startswith("_")
    )
    if not seeds:
        return
    stored = {
        _formula(f["code"]): f["metrics"] for f in archive if f["source"] == "seed"
    }
    candidates, hashes = [], {}
    panel = None
    for path in seeds:
        code = path.read_text()
        hashes[path.stem] = hashlib.sha256(path.read_bytes()).hexdigest()
        metrics = stored.get(_formula(code))
        if metrics is None:
            from alpha_factors.context import build_context
            from alpha_factors.validate import validate
            from run_stage2 import _factor_wide as factor_wide

            if panel is None:
                panel = build_context()
            metrics = validate(
                panel, factor_wide(code, panel), strict=True, check_clones=False
            )
        candidates.append(dict(id=path.stem, code=code, metrics=metrics, source="seed"))
    stats = {
        "programs_stored": len(seeds),
        "valid_sharpes_annualized": [
            c["metrics"]["sharpe"]
            for c in candidates
            if c["metrics"].get("is_valid") and "sharpe" in c["metrics"]
        ],
    }
    with tempfile.TemporaryDirectory(dir=run) as tmp:
        dest = Path(tmp)
        if (run / "run_meta.json").is_file():
            (dest / "run_meta.json").write_bytes((run / "run_meta.json").read_bytes())
        stage2(argv, out_dir=dest, archive=(candidates, stats))
        stem = "stage2_report_strong" if gates == "strong" else "stage2_report"
        card = json.loads((dest / (stem + ".json")).read_text())
        result = dest / (
            "seed_admission_strong.json" if gates == "strong" else "seed_admission.json"
        )
        result.write_text(
            json.dumps(
                dict(
                    seed_sha256=hashes,
                    admitted=card["admitted"],
                    report=card,
                    full_gate_sha256=hashlib.sha256(
                        (run / (stem + ".json")).read_bytes()
                    ).hexdigest(),
                ),
                ensure_ascii=False,
            )
        )
        result.replace(run / result.name)


def seed_controls(exp_dir, listed, start, transform):
    files = sorted(
        p
        for p in (exp_dir / "initial_seeds").glob("*.py")
        if not p.name.startswith("_")
    )
    if not files:
        return {}, {}
    names = {"initial_pool": [p.stem for p in files]}
    full_gate = exp_dir / "stage2_report.json"
    strong = (
        full_gate.is_file()
        and json.loads(full_gate.read_text()).get("gates") == "strong"
    )
    gate_file = exp_dir / (
        "seed_admission_strong.json" if strong else "seed_admission.json"
    )
    if gate_file.is_file():
        gate = json.loads(gate_file.read_text())
        sources = {p.stem: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
        if (
            not full_gate.is_file()
            or hashlib.sha256(full_gate.read_bytes()).hexdigest()
            != gate["full_gate_sha256"]
        ):
            raise ValueError(
                "Seed admission was published for a different selection run"
            )
        if sources != gate["seed_sha256"] or not set(gate["admitted"]) <= set(sources):
            raise ValueError("Seed-only admission and initial source snapshot differ")
        names["initial_pool_admitted"] = gate["admitted"]
    summaries = {
        key: (np.zeros(listed.shape), np.zeros(listed.shape, dtype=bool))
        for key in names
    }
    for path in files:
        x = transform(path.read_text())
        finite = np.isfinite(x)
        for key, members in names.items():
            if path.stem in members:
                total, seen = summaries[key]
                np.add(total, x, out=total, where=finite)
                seen |= finite
    scores = {}
    execution_dates = listed.index[1:].append(
        pd.DatetimeIndex([listed.index[-1].to_pydatetime() + timedelta(days=1)])
    )
    for key, (total, seen) in summaries.items():
        if names[key]:
            total /= len(names[key])
            total[~seen] = np.nan
        else:
            total.fill(np.nan)
        # The execution book starts flat if the gates admit no seeds.
        total[execution_dates < start] = np.nan
        scores[key] = pd.DataFrame(total, index=listed.index, columns=listed.columns)
    return names, scores


def plot_controls(out, controls, dates, final_pnl):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 3.8), layout="constrained")
    ax.plot(dates, np.cumsum(final_pnl), label="Итоговый портфель")
    for book in controls:
        curve = np.cumsum(book["pnl_rub"])
        ax.plot(dates, curve, label=book["label"])
        single, panel = plt.subplots(figsize=(9, 3.2), layout="constrained")
        panel.plot(dates, curve)
        panel.set(title=book["label"], ylabel="Накопленный P&L, ₽")
        single.savefig(out / (book["id"] + ".png"), dpi=130)
        plt.close(single)
    ax.set(ylabel="Накопленный P&L, ₽")
    ax.legend()
    fig.savefig(out / "pool_comparison.png", dpi=130)
    plt.close(fig)


def window_diagnostics(sample, rate, capital, annual_bars):
    ret = sample["r"]
    if ret.empty:
        return {}
    nav = 1 + ret.cumsum()
    peak = nav.cummax().clip(lower=1)
    ulcer = np.sqrt(((nav / peak - 1) ** 2).mean())
    years = len(ret) / annual_bars
    bench = 1 + rate.sum()
    cagr = nav.iloc[-1] ** (1 / years) - 1 if nav.iloc[-1] > 0 else np.nan
    return {
        "Net, %": 100 * ret.sum(),
        "P&L, ₽": capital * ret.sum(),
        "CAGR, %": 100 * cagr,
        "Ulcer Index, % NAV": 100 * ulcer,
        "Martin ratio": (cagr - (bench ** (1 / years) - 1)) / ulcer
        if ulcer > 0 and bench > 0
        else np.nan,
        "Оборот, ₽": capital * sample["tau"].sum(),
        **{
            key + "_rub": sample[key].sum()
            for key in (
                "price_pnl",
                "execution_pnl",
                "dividend_cash",
                "commission",
                "spread",
                "borrow",
            )
            if key in sample
        },
    }


def run_evaluator(meta):
    """Use the original objective and book, including for stand-alone final replay."""
    if not meta.get("fitness"):
        return None
    os.environ.setdefault("ALPHA_FITNESS_METRIC", meta["fitness"])
    os.environ.setdefault("ALPHA_FITNESS_BOOK", meta.get("fitness_book", "b1"))
    from alpha_factors import validate as evaluator

    if evaluator.FITNESS_METRIC != evaluator._FITNESS_ALIASES.get(
        meta["fitness"], meta["fitness"]
    ) or evaluator.FITNESS_BOOK != meta.get("fitness_book", evaluator.FITNESS_BOOK):
        raise ValueError(
            "Final evaluator differs from the run objective or evaluation book"
        )
    return evaluator


def blend_fitness(evaluator, signal, panel, bars):
    """Score a contiguous observed window once using the run's native objective."""
    if evaluator is None or bars.empty:
        return None
    prefix = panel.loc[: bars[-1]]
    # A portfolio signal has columns for the full horizon, including later listings.
    observed = signal.loc[: bars[-1], signal.columns.isin(prefix.index.unique("secid"))]
    section = observed.loc[bars[0] :]
    if not section.index.equals(bars) or not section.notna().any().any():
        return None
    card = evaluator.validate(prefix, observed, readout_start=bars[0], strict=True)
    return card["fitness"] if card["is_valid"] else None
