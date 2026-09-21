#!/usr/bin/env python
"""Контур A против контура B: разрыв между окном отбора и отложенной выборкой.

Тезис, который таблица обслуживает: без вырезанных окон метрики завышены. В контуре A
стат-тесты и метрики стоят на одном окне 2023-2024, поэтому уровень VAL там взят с
запасом; в контуре B библиотека отбиралась на вырезанных окнах 2014-2022, а 2023-2024
для неё — обычное окно чтения.

Мера завышения — разрыв VAL минус TEST по одному и тому же подходу. Сравниваются роли
наборов, а не имена: base347 контура A и base118/base190 контура B — один и тот же
набор допуска, только из разных прогонов.

Наборы из пула 448 в обоих контурах считаются по одному кэшу и от прогона не зависят:
они идут отдельным блоком как общая точка отсчёта.

    PYTHONPATH=src .venv/bin/python scripts/contour_ab_table.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
sys.path.insert(0, str(ROOT / "scripts"))

from plot_contourB_windows import label_of, role_of  # noqa: E402

CONTOURS = {
    "A (exp_22, без вырезов)": EXPERIMENTS / "fullfit_compare",
    "B (exp_909, вырезы)": EXPERIMENTS / "contourB_exp_909",
    "B (exp_910, вырезы)": EXPERIMENTS / "contourB_exp_910",
}
VAL, TEST = "val_2023_2024", "test_2025_2026"


def rows(tag: str, path: Path, metric: str) -> list[dict]:
    report = json.loads((path / "report.json").read_text())
    out = []
    for name, entry in report["sets"].items():
        for arm, windows in entry["arms"].items():
            if VAL not in windows or TEST not in windows:
                continue
            role = role_of(name)
            val, test = windows[VAL][metric], windows[TEST][metric]
            out.append({
                "контур": tag,
                "подход": label_of(role),
                "метод": arm,
                "N": entry["n_factors"],
                "от_прогона": not role.startswith("pool448"),
                "VAL": val,
                "TEST": test,
                "разрыв": val - test,
            })
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="контур A против контура B: разрыв VAL-TEST")
    ap.add_argument("--metric", default="net_pnl", choices=("net_pnl", "sharpe", "calmar"))
    ap.add_argument("--out-dir", default="experiments/exp_909_910")
    args = ap.parse_args(argv)

    frame = pd.DataFrame([r for tag, path in CONTOURS.items()
                          for r in rows(tag, path, args.metric)])
    scale = 100.0 if args.metric == "net_pnl" else 1.0
    for col in ("VAL", "TEST", "разрыв"):
        frame[col] = frame[col] * scale

    dst = ROOT / args.out_dir
    dst.mkdir(parents=True, exist_ok=True)
    path = dst / f"contour_ab_{args.metric}.csv"
    frame.to_csv(path, index=False)

    lib = frame[frame["от_прогона"]]
    pool = frame[~frame["от_прогона"]].drop_duplicates(subset=["подход", "метод"])

    fmt = (lambda v: f"{v:+.1f}") if args.metric == "net_pnl" else (lambda v: f"{v:+.2f}")
    print("Библиотеки после эволюции: разрыв между окном 2023-2024 и холдаутом\n")
    view = lib.pivot_table(index=["подход", "метод"], columns="контур",
                           values=["VAL", "TEST", "разрыв"], aggfunc="first")
    print(view.to_string(float_format=fmt))

    print("\nСредний разрыв по контуру (библиотеки после эволюции):")
    print(lib.groupby("контур")["разрыв"].agg(["mean", "median", "count"])
          .to_string(float_format=fmt))

    print("\nНаборы из пула 448 — общая точка отсчёта, от прогона не зависят:")
    print(pool[["подход", "метод", "VAL", "TEST", "разрыв"]]
          .sort_values("TEST", ascending=False).to_string(index=False, float_format=fmt))
    print(f"\nwrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
