"""Кривые книги и сводка метрик стадии 3 на окне валидации 2023-2024.

Читает champion/research_metrics.json и daily_research[close].csv, разложенные по
experiments/exp_<N>/stage3/<библиотека>__<комбайнер>/, и пишет рядом графики и таблицу.

Кодировка серий: цвет — библиотека допуска, стиль линии — комбайнер. Два канала вместо
шести оттенков: пары остаются различимы при дальтонизме и в чёрно-белой печати.

Запуск: .venv/bin/python scripts/plot_stage3_validation.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
VAL_START = pd.Timestamp("2023-01-01")
VAL_END = pd.Timestamp("2024-12-31")

EXPS = (909, 910)
LIBS = ("strong", "ensemble", "ensemble_nobh")
ARMS = ("equal_rank", "ic_blend")

LIB_COLOR = {"strong": "#0072B2", "ensemble": "#D55E00", "ensemble_nobh": "#009E73"}
ARM_STYLE = {"equal_rank": "-", "ic_blend": "--"}
# Имена наборов для отчёта: strong — самый строгий отбор и меньше всего факторов,
# medium — пресет ensemble, base — ensemble без поправки Бенджамини-Хохберга (почти все).
LIB_LABEL = {"strong": "strong", "ensemble": "medium", "ensemble_nobh": "base"}

SURFACE = "#fcfcfb"
INK = "#1a1a1a"
MUTED = "#6b6b6b"
GRID = "#e3e3e0"

# Один контур издержек: 3 бп за сторону, уже заложенные в симулятор
# (factor_portfolio/tz_sim.py COMMISSION = 0.0003, п.14 ТЗ). Это базовый контур отчёта
# от 14.08.2026 (docs/combiners_race_src/main.tex: 3 б.п. за сторону с оборота обеих ног,
# тариф тейкера МосБиржи вместе с клиринговой комиссией).
#
# Столбцы sharpe_10bps / sharpe_30bps / доходность_30bps убраны из таблицы 14.09.2026.
# Их считал ЭТОТ скрипт: он вычитал надбавку bps * traded_notional / equity из ряда `ret`,
# в котором комиссия 3 бп уже сидела, поэтому фактические уровни были 13 и 33 бп, а
# подписаны были как 10 и 30.
#
# Не путать с одноимёнными карточками research_close_10bps / research_close_30bps в
# champion/research_metrics.json: те считает run_stage3.py:745-748 отдельными симуляциями,
# подменяя commission целиком на 0.001 и 0.003, и там уровни ровно 10 и 30 бп. Этот скрипт
# те карточки не читает.
#
# Отдельная чувствительность к комиссии живёт в scripts/fee_sensitivity.py (П-19, 3/10/25/50 бп
# и издержка безубыточности) и считается там, а не здесь.


def _card(metrics: dict, card: str, field: str) -> float:
    value = metrics.get(card, {}).get(field)
    return float("nan") if value is None else float(value)


ANNUAL_BARS = 252

# Эталоны идут серым и вне категориальной палитры: это не седьмая и восьмая серии,
# а опорные уровни. IMOEX — рынок, RUONIA — безрисковая ставка.
BENCH_COLOR = "#6b6b6b"
BENCH_STYLE = {"IMOEX": (0, (1, 0)), "RUONIA": (0, (3, 2, 1, 2))}


def benchmarks() -> pd.DataFrame:
    """Накопленный рост IMOEX и RUONIA по окну валидации, старт 1.0.

    Партиция val — это ровно 2023-01-03..2024-12-30, то есть окно валидации; TEST
    (2025+) не читается.
    """
    import sys

    sys.path.insert(0, str(ROOT / "src"))
    from foundation.market_series import market_return, ruonia_daily_rate
    from foundation.panel_loader import load_panel

    panel = load_panel("val")
    imoex = market_return(panel).sort_index()
    ruonia = ruonia_daily_rate(panel).sort_index()
    out = pd.DataFrame({"IMOEX": (1.0 + imoex).cumprod(),
                        "RUONIA": (1.0 + ruonia).cumprod()})
    return out.loc[(out.index >= VAL_START) & (out.index <= VAL_END)]


def window_metrics(daily: pd.DataFrame) -> dict[str, float]:
    """Метрики ТОЛЬКО по срезу окна. Издержки — 3 бп за сторону, уже в ряду.

    Карточки research_* в champion/research_metrics.json считаются по всей симуляции
    2014-2024, включая обучение (`days`=2759), а `selection_window` описывает лишь окно
    отбора. Для вывода о валидации нужен пересчёт по срезу, что и делает эта функция.
    """
    ret = daily["ret"].astype(float).fillna(0.0)
    equity = (1.0 + ret).cumprod()
    years = len(ret) / ANNUAL_BARS
    total = float(equity.iloc[-1]) - 1.0
    cagr = float(equity.iloc[-1]) ** (1.0 / years) - 1.0 if years > 0 else float("nan")
    sd = float(ret.std())
    sharpe = float(ret.mean()) / sd * (ANNUAL_BARS ** 0.5) if sd > 0 else float("nan")
    downside = ret[ret < 0]
    dsd = float(downside.std()) if len(downside) > 1 else float("nan")
    sortino = float(ret.mean()) / dsd * (ANNUAL_BARS ** 0.5) if dsd and dsd > 0 else float("nan")
    mdd = float((1.0 - equity / equity.cummax()).max())
    return {"total_return": total, "cagr": cagr, "sharpe": sharpe, "sortino": sortino,
            "max_drawdown": mdd, "calmar": cagr / mdd if mdd > 0 else float("nan")}


def load(exp: int) -> dict[tuple[str, str], dict]:
    """Кривые и пересчитанные по окну метрики для каждой пары (библиотека, комбайнер)."""
    out: dict[tuple[str, str], dict] = {}
    for lib in LIBS:
        for arm in ARMS:
            d = EXPERIMENTS / f"exp_{exp}" / "stage3" / f"{lib}__{arm}"
            mpath = d / "research_metrics.json"
            if not mpath.exists():
                continue
            daily = pd.read_csv(d / "daily_research[close].csv", parse_dates=["date"])
            daily = daily.set_index("date")
            val = daily.loc[(daily.index >= VAL_START) & (daily.index <= VAL_END)].copy()
            # B2 пишется с другой шапкой: begin,net,equity — без оборота и без ret
            b2 = pd.read_csv(d / "daily_research[B2].csv", parse_dates=["begin"])
            b2 = b2.set_index("begin")
            b2v = b2.loc[(b2.index >= VAL_START) & (b2.index <= VAL_END)].copy()
            b2v["ret"] = b2v["equity"].pct_change().fillna(0.0)
            out[(lib, arm)] = {
                "metrics": json.loads(mpath.read_text()),
                "equity": val["equity"] / val["equity"].iloc[0],
                "window": window_metrics(val),
                "window_b2": window_metrics(b2v),
            }
    return out


def plot_equity(exp: int, data: dict[tuple[str, str], dict], dst: Path,
                bench: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(11, 6), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    for name in bench.columns:
        series = bench[name] / bench[name].iloc[0]
        ax.plot(series.index, series.values, color=BENCH_COLOR,
                linestyle=BENCH_STYLE[name], linewidth=1.6, label=name, zorder=1)
    ends = []
    for (lib, arm), row in data.items():
        eq = row["equity"]
        ax.plot(eq.index, eq.values, color=LIB_COLOR[lib], linestyle=ARM_STYLE[arm],
                linewidth=2.0, label=f"{LIB_LABEL[lib]} · {arm}")
        ends.append((float(eq.iloc[-1]), eq.index[-1]))

    # Прямые подписи концов — второй канал опознания помимо легенды. Близкие концы
    # разводятся по вертикали, иначе три подписи садятся друг на друга.
    span = max(v for v, _ in ends) - min(v for v, _ in ends)
    gap = max(span * 0.045, 0.012)
    placed: list[float] = []
    for value, when in sorted(ends):
        y = value if not placed else max(value, placed[-1] + gap)
        placed.append(y)
        ax.annotate(f"{value:.2f}x", xy=(when, y), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=9,
                    color=MUTED, annotation_clip=False)
    ax.axhline(1.0, color=GRID, linewidth=1.0, zorder=0)
    ax.set_title(f"exp_{exp}: книга B1 на валидации 2023–2024, обучение 2013–2022",
                 color=INK, fontsize=13, pad=14, loc="left")
    ax.set_ylabel("капитал, кратно старту", color=MUTED, fontsize=10)
    ax.grid(True, color=GRID, linewidth=0.8, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.margins(x=0.06)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK, ncol=2, loc="upper left")
    fig.tight_layout()
    fig.savefig(dst, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def plot_pnl_drawdown(exp: int, data: dict[tuple[str, str], dict], dst: Path,
                      bench: pd.DataFrame) -> None:
    """Две панели на одной временной оси: накопленный PnL и просадка от пика."""
    fig, (ax_p, ax_d) = plt.subplots(2, 1, figsize=(11, 8), facecolor=SURFACE,
                                     sharex=True,
                                     gridspec_kw={"height_ratios": [2, 1], "hspace": 0.12})
    for ax in (ax_p, ax_d):
        ax.set_facecolor(SURFACE)
        ax.grid(True, color=GRID, linewidth=0.8, alpha=0.9)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(GRID)
        ax.tick_params(colors=MUTED, labelsize=9)

    for name in bench.columns:
        series = bench[name] / bench[name].iloc[0]
        ax_p.plot(series.index, (series.values - 1.0) * 100.0, color=BENCH_COLOR,
                  linestyle=BENCH_STYLE[name], linewidth=1.6, label=name, zorder=1)
        bdd = (series / series.cummax() - 1.0) * 100.0
        ax_d.plot(bdd.index, bdd.values, color=BENCH_COLOR,
                  linestyle=BENCH_STYLE[name], linewidth=1.6, zorder=1)

    ends = []
    for (lib, arm), row in data.items():
        eq = row["equity"]
        pnl = (eq - 1.0) * 100.0
        dd = (eq / eq.cummax() - 1.0) * 100.0
        style = dict(color=LIB_COLOR[lib], linestyle=ARM_STYLE[arm], linewidth=2.0)
        ax_p.plot(pnl.index, pnl.values, label=f"{LIB_LABEL[lib]} · {arm}", **style)
        ax_d.plot(dd.index, dd.values, **style)
        ends.append((float(pnl.iloc[-1]), pnl.index[-1]))

    span = max(v for v, _ in ends) - min(v for v, _ in ends)
    gap = max(span * 0.05, 1.5)
    placed: list[float] = []
    for value, when in sorted(ends):
        y = value if not placed else max(value, placed[-1] + gap)
        placed.append(y)
        ax_p.annotate(f"{value:+.0f}%", xy=(when, y), xytext=(8, 0),
                      textcoords="offset points", va="center", fontsize=9,
                      color=MUTED, annotation_clip=False)

    ax_p.axhline(0.0, color="#b3b3b0", linewidth=1.2, zorder=0)
    ax_p.set_title(f"exp_{exp}: PnL и просадка на валидации 2023–2024, обучение 2013–2022",
                   color=INK, fontsize=13, pad=14, loc="left")
    ax_p.set_ylabel("накопленный PnL, %", color=MUTED, fontsize=10)
    ax_p.legend(frameon=False, fontsize=9, labelcolor=INK, ncol=2, loc="upper left")
    ax_p.margins(x=0.06)
    ax_d.set_ylabel("просадка от пика, %", color=MUTED, fontsize=10)
    ax_d.axhline(0.0, color="#b3b3b0", linewidth=1.2, zorder=0)
    fig.tight_layout()
    fig.savefig(dst, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def table(exp: int, data: dict[tuple[str, str], dict]) -> pd.DataFrame:
    rows = []
    for (lib, arm), row in data.items():
        w = row["window"]
        rows.append({
            "эксперимент": exp,
            "библиотека": LIB_LABEL[lib],
            "комбайнер": arm,
            "доходность": w["total_return"],
            "годовых": w["cagr"],
            "sharpe": w["sharpe"],
            "sortino": w["sortino"],
            "calmar": w["calmar"],
            "max_drawdown": w["max_drawdown"],
            "sharpe_b2": row["window_b2"]["sharpe"],
            "полный_период_sharpe": _card(row["metrics"], "research_close", "sharpe"),
        })
    return pd.DataFrame(rows)


def main() -> None:
    data = {exp: load(exp) for exp in EXPS}
    bench = benchmarks()
    print("эталоны 2023-2024: " + ", ".join(
        f"{c} {(bench[c].iloc[-1] / bench[c].iloc[0] - 1) * 100:+.1f}%" for c in bench))
    frames = []
    for exp in EXPS:
        plots = EXPERIMENTS / f"exp_{exp}" / "plots"
        plots.mkdir(parents=True, exist_ok=True)
        plot_equity(exp, data[exp], plots / "equity_validation_2023_2024.png", bench)
        plot_pnl_drawdown(exp, data[exp], plots / "pnl_drawdown_2023_2024.png", bench)
        df = table(exp, data[exp])
        df.to_csv(EXPERIMENTS / f"exp_{exp}" / "metrics_validation_2023_2024.csv",
                  index=False)
        frames.append(df)
        print(f"exp_{exp}: {len(data[exp])} конфигураций")

    summary = pd.concat(frames, ignore_index=True)
    out = EXPERIMENTS / "stage3_validation_2023_2024.md"
    lines = ["# Стадия 3 на валидации 2023-2024", "",
             "Обучение 2013-01-01..2022-12-31, метрики пересчитаны ПО СРЕЗУ",
             "2023-01-01..2024-12-31 из подневных кривых; холдаут 2025+ не вскрывался",
             "(`--skip-holdout`). Книга B1, top-k/drop-n.", "",
             "Издержки: комиссия 3 бп за сторону, заложена в симулятор",
             "(`factor_portfolio/tz_sim.py` COMMISSION = 0.0003, п.14 ТЗ). Это базовый",
             "контур отчёта от 14.08.2026. Другие уровни комиссии здесь не считаются:",
             "чувствительность живёт в `scripts/fee_sensitivity.py` (П-19).", "",
             "Столбец `полный_период_sharpe` — значение из карточки",
             "`champion/research_metrics.json`: оно считается по всей симуляции",
             "2014-2024 (`days`=2759), то есть вместе с обучением, и для вывода о",
             "валидации не годится. Оставлен для сверки.", ""]
    lines.append(summary.round(3).to_markdown(index=False))
    out.write_text("\n".join(lines) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
