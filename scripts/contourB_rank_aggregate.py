#!/usr/bin/env python
"""Свод подходов по розыгрышам выреза: средний ранг со штрафом за разброс.

Два розыгрыша дают разный ответ на вопрос «какой набор брать»: у exp_909 лучший —
strong 27, у exp_910 тот же по роли набор предпоследний. Уровень метрик у розыгрышей
разный, поэтому сравнивать их напрямую нельзя, а ранги внутри розыгрыша — можно.

Единица сравнения — пара (роль набора, комбайнер). Роль, а не имя: библиотеки
называются base118 у 909 и base190 у 910, но это один и тот же набор допуска.

    score = средний ранг + λ · размах рангов        (меньше — лучше)

Штраф за размах и есть «минимизировать разброс при максимуме ранга». Таблица печатается
сразу для трёх λ, чтобы было видно, меняет ли штраф порядок вообще.

ВАЖНО: размах по двум точкам — слабая оценка разброса, λ выбрана произвольно. Это способ
упорядочить показ, а не статистический критерий.

    PYTHONPATH=src .venv/bin/python scripts/contourB_rank_aggregate.py
    ... scripts/contourB_rank_aggregate.py --window val_2023_2024 --metric sharpe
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

from plot_contourB_windows import label_of, role_of  # noqa: E402  общая конвенция ролей

EXPS = (909, 910)
ARMS = ("equal_rank", "ic_blend")
LAMBDAS = (0.0, 0.5, 1.0)


def load(exp: int, window: str, metric: str) -> dict[tuple[str, str], float]:
    """Метрика окна по паре (роль набора, комбайнер) для одного розыгрыша."""
    path = EXPERIMENTS / f"contourB_exp_{exp}" / "report.json"
    report = json.loads(path.read_text())
    out: dict[tuple[str, str], float] = {}
    for name, entry in report["sets"].items():
        for arm, windows in entry["arms"].items():
            if window not in windows:
                continue
            out[(role_of(name), arm)] = float(windows[window][metric])
    if not out:
        raise SystemExit(f"в {path} нет окна {window}")
    return out


def table(window: str, metric: str, *, only_dependent: bool = False) -> pd.DataFrame:
    values = {exp: load(exp, window, metric) for exp in EXPS}
    common = sorted(set.intersection(*(set(v) for v in values.values())))
    rows = []
    for key in common:
        role, arm = key
        # Наборы из пула 448 строятся до эволюции и от розыгрыша не зависят: в обоих
        # прогонах это буквально один и тот же ряд. Нулевой разброс у них бесплатный,
        # и ставить их в один зачёт с библиотеками по устойчивости нельзя.
        depends = not role.startswith("pool448")
        if only_dependent and not depends:
            continue
        row = {"подход": label_of(role), "комбайнер": arm,
               "от_розыгрыша": "да" if depends else "нет"}
        for exp in EXPS:
            row[f"{metric}_{exp}"] = values[exp][key]
        rows.append(row)
    frame = pd.DataFrame(rows)
    for exp in EXPS:
        # Ранг 1 — лучший результат внутри своего розыгрыша.
        frame[f"ранг_{exp}"] = frame[f"{metric}_{exp}"].rank(ascending=False, method="min")
    ranks = frame[[f"ранг_{e}" for e in EXPS]]
    frame["средний_ранг"] = ranks.mean(axis=1)
    frame["размах"] = ranks.max(axis=1) - ranks.min(axis=1)
    frame[f"средний_{metric}"] = frame[[f"{metric}_{e}" for e in EXPS]].mean(axis=1)
    for lam in LAMBDAS:
        frame[f"score_{lam:g}"] = frame["средний_ранг"] + lam * frame["размах"]
    return frame.sort_values("score_0.5").reset_index(drop=True)


SURFACE, INK, MUTED, GRID = "#fcfcfb", "#1a1a1a", "#6b6b6b", "#e3e3e0"


def dumbbell(frame: pd.DataFrame, window: str, metric: str, dst: Path) -> None:
    """Ранг в каждом розыгрыше двумя точками на одной линии.

    Длина отрезка и есть разброс: подход, прыгающий с первого места на седьмое, виден
    без чтения чисел. Порядок сверху вниз — по score с λ=0.5.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from plot_contourB_windows import ROLE_COLOR, ROLE_LABEL

    label_to_role = {ROLE_LABEL.get(k, k): k for k in ROLE_COLOR}
    label_to_role.update({"strong": "strong", "medium": "medium", "base": "base"})

    data = frame.sort_values("score_0.5", ascending=False).reset_index(drop=True)
    scale = 100.0 if metric == "net_pnl" else 1.0
    unit = "%" if metric == "net_pnl" else ""
    height = 1.0 + 0.42 * len(data)
    fig, ax = plt.subplots(figsize=(11.5, height), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    for y, row in data.iterrows():
        color = ROLE_COLOR.get(label_to_role.get(row["подход"], ""), "#999999")
        r9, r10 = row["ранг_909"], row["ранг_910"]
        ax.plot([r9, r10], [y, y], color=color, linewidth=2.0, alpha=0.55, zorder=1)
        ax.scatter([r9], [y], s=58, color=color, zorder=3, label="_")
        ax.scatter([r10], [y], s=58, facecolor=SURFACE, edgecolor=color, linewidth=1.8,
                   zorder=3)
        mean = row[f"средний_{metric}"] * scale
        ax.annotate(f"среднее {mean:+.1f}{unit} · размах {int(row['размах'])}",
                    xy=(data[["ранг_909", "ранг_910"]].to_numpy().max() + 0.45, y),
                    fontsize=8.5, color=MUTED, va="center")
    ax.set_yticks(range(len(data)))
    ax.set_yticklabels([f"{r['подход']} · {r['комбайнер']}" for _, r in data.iterrows()],
                       fontsize=9.5, color=INK)
    ax.set_xlabel("место внутри розыгрыша (1 — лучшее)", color=MUTED, fontsize=10)
    ax.set_xticks(range(1, len(data) + 1))
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.grid(True, axis="x", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.margins(x=0.30, y=0.02)
    filled = plt.Line2D([], [], marker="o", linestyle="", color=MUTED, label="exp_909")
    hollow = plt.Line2D([], [], marker="o", linestyle="", markerfacecolor=SURFACE,
                        markeredgecolor=MUTED, color=MUTED, label="exp_910")
    ax.legend(handles=[filled, hollow], frameon=False, fontsize=9, loc="lower left",
              labelcolor=INK)
    ax.set_title(f"Окно {window}, метрика {metric}: место подхода в каждом розыгрыше\n"
                 "длина отрезка — разброс между розыгрышами; сверху те, у кого хороший "
                 "ранг и малый разброс",
                 color=INK, fontsize=11, loc="left")
    fig.tight_layout()
    fig.savefig(dst, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    print(f"wrote {dst.relative_to(ROOT)}")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="свод рангов подходов по розыгрышам выреза")
    ap.add_argument("--window", default="test_2025_2026",
                    choices=("test_2025_2026", "val_2023_2024", "full_2013_2026"))
    ap.add_argument("--metric", default="net_pnl",
                    choices=("net_pnl", "sharpe", "calmar"))
    ap.add_argument("--out-dir", default="experiments/exp_909_910")
    ap.add_argument("--only-dependent", action="store_true",
                    help="оставить только подходы, зависящие от розыгрыша: библиотеки "
                         "допуска и кластеры на них. Наборы из пула 448 в обоих прогонах "
                         "дают один и тот же ряд, их устойчивость ничего не значит")
    args = ap.parse_args(argv)

    frame = table(args.window, args.metric, only_dependent=args.only_dependent)
    dst = ROOT / args.out_dir
    dst.mkdir(parents=True, exist_ok=True)
    suffix = "_dependent" if args.only_dependent else ""
    path = dst / f"rank_aggregate_{args.window}_{args.metric}{suffix}.csv"
    frame.to_csv(path, index=False)

    scale = 100.0 if args.metric == "net_pnl" else 1.0
    unit = "%" if args.metric == "net_pnl" else ""
    show = pd.DataFrame({
        "подход": frame["подход"],
        "метод": frame["комбайнер"],
        "от розыгр.": frame["от_розыгрыша"],
        "ранг 909": frame["ранг_909"].astype(int),
        "ранг 910": frame["ранг_910"].astype(int),
        "ср. ранг": frame["средний_ранг"],
        "размах": frame["размах"].astype(int),
        f"909{unit}": frame[f"{args.metric}_909"] * scale,
        f"910{unit}": frame[f"{args.metric}_910"] * scale,
        f"среднее{unit}": frame[f"средний_{args.metric}"] * scale,
        "score λ=0": frame["score_0"],
        "score λ=0.5": frame["score_0.5"],
        "score λ=1": frame["score_1"],
    })
    print(f"окно {args.window}, метрика {args.metric}, {len(frame)} подходов "
          f"(роль набора × комбайнер)\n")
    print(show.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print(f"\nwrote {path.relative_to(ROOT)}")

    order = {lam: list(frame.sort_values(f"score_{lam:g}")["подход"]
                       + " · " + frame.sort_values(f"score_{lam:g}")["комбайнер"])
             for lam in LAMBDAS}
    same = all(order[lam] == order[LAMBDAS[0]] for lam in LAMBDAS)
    print("порядок при λ = 0, 0.5, 1 " + ("совпадает: штраф ничего не решает"
                                          if same else "различается: штраф решает"))
    print("размах считается по двум точкам, λ выбрана произвольно — это способ "
          "упорядочить показ, а не статистический критерий")
    dumbbell(frame, args.window, args.metric,
             dst / f"rank_dumbbell_{args.window}_{args.metric}{suffix}.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
