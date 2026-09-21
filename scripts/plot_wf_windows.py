"""Капитал и просадка на двух окнах предсказания против IMOEX и RUONIA.

Комбайнер учится на трейне 2013-2022 и замораживается; окно предсказания читается целиком,
без дообучения внутри него (scripts/wf_train_predict_val.py). Здесь рисуются оба окна:

    wf_val    2023-2024 — тестовое окно кампании розыгрышей выреза
    wf_test   2025-2026 — отложенная выборка, партиция test

Серии: три набора допуска (цвет) на два комбайнера (стиль линии), режим обучения `single`.
Эталоны IMOEX и RUONIA идут серым и вне категориальной палитры: это не седьмая и восьмая
серии, а опорные уровни — рынок и безрисковая ставка.

Отложенная выборка одноразовая. Скрипт её только ЧИТАЕТ, поэтому требует уже поставленной
метки exp_<N>/test/UNLOCKED_ONCE.flag: первым открывающим он быть не может.

    .venv/bin/python scripts/plot_wf_windows.py
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = ROOT / "experiments"
sys.path.insert(0, str(ROOT / "src"))

EXPS = (909, 910)
LIBS = ("strong", "ensemble", "ensemble_nobh")
ARMS = ("equal_rank", "ic_blend")
# Режим обучения один: фит на всём трейне 2013-2022, модель заморожена.
MODES = ("single",)
MODE = "single"
# Книга: 3 имени в лонг и 3 в шорт, за бар выбывает не более двух с КАЖДОЙ стороны
# (beta_neutral: out_l и out_s считаются раздельно). Прогоны лежат в каталогах с
# суффиксом _k3, чтобы не смешиваться с дефолтной геометрией top-10/drop-1.
TOP_K, N_DROP = 3, 2
MODE_WIDTH = {"single": 0.85, "stepwise_mean": 0.7, "stepwise_last": 0.6}
MODE_ALPHA = {"single": 1.0, "stepwise_mean": 0.75, "stepwise_last": 0.5}
# Толщина основных серий и эталонов. На четырнадцати годах кривая с шириной больше
# единицы сливается в полосу и съедает различия между наборами.
LINE_WIDTH = 0.85
BENCH_WIDTH = 0.8

LIB_COLOR = {"strong": "#0072B2", "ensemble": "#D55E00", "ensemble_nobh": "#009E73"}
ARM_STYLE = {"equal_rank": "-", "ic_blend": (0, (4, 1.6))}
LIB_LABEL = {"strong": "strong", "ensemble": "medium", "ensemble_nobh": "base"}

SURFACE = "#fcfcfb"
INK = "#1a1a1a"
MUTED = "#6b6b6b"
GRID = "#e3e3e0"
BENCH_COLOR = "#8a8a8a"
BENCH_STYLE = {"IMOEX": (0, (1, 0)), "RUONIA": (0, (3, 2, 1, 2))}

# Один контур издержек: 3 бп за сторону, уже в ряду (tz_sim.COMMISSION = 0.0003, п.14 ТЗ).
WINDOWS = {
    "wf_val_k3": ("2023-2024", "тестовое окно кампании"),
    "wf_test_k3": ("2025-2026", "отложенная выборка"),
    "wf_2326_k3": ("2023-2026", "тест кампании и отложенная выборка подряд"),
    "wf_1326_k3": ("2013-2026", "вся история; до 2022-12-31 окно совпадает с трейном"),
}

# Вертикальные засечки внутри окна: где кончается обучающий отрезок и где начинается
# отложенная выборка. Без них сплошная кривая через 2022 читается как один режим.
MARKS = {
    "wf_2326_k3": (("2025-01-01", "холдаут"),),
    "wf_1326_k3": (("2023-01-01", "конец трейна"), ("2025-01-01", "холдаут")),
}


def _pct(series: pd.Series) -> pd.Series:
    """Капитал в процентах от старта: 1.0 -> 0 %, 1.15 -> +15 %."""
    return (series / series.iloc[0] - 1.0) * 100.0


def benchmarks(lo: pd.Timestamp, hi: pd.Timestamp, *, need_test: bool) -> pd.DataFrame:
    """Накопленный рост IMOEX и RUONIA на окне, старт 1.0."""
    from foundation.market_series import market_return, ruonia_daily_rate
    from foundation.panel_loader import load_panel

    if need_test:
        from foundation.holdout_lock import is_unlocked
        if not any(is_unlocked(exp) for exp in EXPS):
            raise SystemExit("отложенная выборка ещё не открыта: сначала прогон "
                             "wf_train_predict_val.py --holdout")
        os.environ["ALPHA_PARTITION"] = "test"
        panel = load_panel("train_val_test")
    else:
        panel = load_panel("train_val")
    imoex = market_return(panel).sort_index()
    ruonia = ruonia_daily_rate(panel).sort_index()
    out = pd.DataFrame({"IMOEX": imoex, "RUONIA": ruonia})
    out = out.loc[(out.index >= lo) & (out.index <= hi)]
    return (1.0 + out.fillna(0.0)).cumprod()


def curves(window: str, modes: tuple[str, ...] = (MODE,),
           ) -> dict[tuple[int, str, str, str], pd.Series]:
    """Кривые капитала по (прогон, набор, комбайнер, режим обучения)."""
    out: dict[tuple[int, str, str, str], pd.Series] = {}
    for exp in EXPS:
        for lib in LIBS:
            cell = EXPERIMENTS / f"exp_{exp}" / window / f"selected_{lib}"
            for arm in ARMS:
                for mode in modes:
                    path = cell / f"daily_{arm}_{mode}.csv"
                    if not path.is_file():
                        continue
                    daily = pd.read_csv(path, parse_dates=["begin"]).set_index("begin")
                    out[(exp, lib, arm, mode)] = daily["equity"].astype(float)
    if not out:
        raise SystemExit(f"нет рядов {window}: сначала scripts/wf_train_predict_val.py")
    return out


def _style(ax) -> None:
    ax.set_facecolor(SURFACE)
    ax.grid(True, color=GRID, linewidth=0.7, alpha=0.9)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)


def _draw(ax_eq, ax_dd, series: pd.Series, *, color: str, style, width: float,
          alpha: float, label: str | None, ends: list | None = None) -> None:
    pct = _pct(series)
    ax_eq.plot(pct.index, pct.values, color=color, linestyle=style, linewidth=width,
               alpha=alpha, label=label, zorder=2)
    dd = (series / series.cummax() - 1.0) * 100.0
    ax_dd.plot(dd.index, dd.values, color=color, linestyle=style,
               linewidth=max(width - 0.1, 0.5), alpha=alpha, zorder=2)
    if ends is not None:
        ends.append((float(pct.iloc[-1]), pct.index[-1], color))


def _label_ends(ax, ends: list) -> None:
    """Прямые подписи итогового PnL у правого края — второй канал опознания серии.

    Близкие концы разводятся по вертикали: без этого подписи садятся друг на друга.
    """
    if not ends:
        return
    span = max(v for v, _, _ in ends) - min(v for v, _, _ in ends)
    gap = max(span * 0.055, 2.2)
    placed: list[float] = []
    for value, when, color in sorted(ends):
        y = value if not placed else max(value, placed[-1] + gap)
        placed.append(y)
        ax.annotate(f"{value:+.0f}%", xy=(when, y), xytext=(5, 0),
                    textcoords="offset points", va="center", fontsize=7.5,
                    color=color, annotation_clip=False, zorder=4)


def _frame(window: str, data: dict, title: str, dst: Path, draw) -> None:
    label, kind = WINDOWS[window]
    lo = min(s.index.min() for s in data.values())
    hi = max(s.index.max() for s in data.values())
    # Партиция test нужна любому окну, заходящему за 2025-01-01, а не только тому, что
    # названо «холдаут»: иначе эталоны обрываются на конце train_val и кривые висят без
    # опоры на правой половине графика.
    bench = benchmarks(lo, hi, need_test=hi >= pd.Timestamp("2025-01-01"))

    fig, axes = plt.subplots(2, len(EXPS), figsize=(13.5, 8), facecolor=SURFACE,
                             sharex="col", sharey="row",
                             gridspec_kw={"height_ratios": (2, 1)})
    for col, exp in enumerate(EXPS):
        ax_eq, ax_dd = axes[0][col], axes[1][col]
        _style(ax_eq)
        _style(ax_dd)
        ends: list = []
        for name in bench.columns:
            series = _pct(bench[name])
            ax_eq.plot(series.index, series.values, color=BENCH_COLOR,
                       linestyle=BENCH_STYLE[name], linewidth=BENCH_WIDTH,
                       label=name if col == 0 else None, zorder=1)
            ends.append((float(series.iloc[-1]), series.index[-1], BENCH_COLOR))
        draw(ax_eq, ax_dd, exp, col, ends)
        _label_ends(ax_eq, ends)
        for i, (when, note) in enumerate(MARKS.get(window, ())):
            mark = pd.Timestamp(when)
            if not (lo <= mark <= hi):
                continue
            for ax in (ax_eq, ax_dd):
                ax.axvline(mark, color=MUTED, linewidth=1.0, linestyle=(0, (2, 3)),
                           zorder=1)
            # Соседние засечки стоят близко: подписи разводятся по вертикали, иначе
            # накладываются друг на друга.
            ax_eq.annotate(note, xy=(mark, 1.0), xycoords=("data", "axes fraction"),
                           xytext=(4, -10 - 13 * i), textcoords="offset points",
                           fontsize=8.5, color=MUTED, ha="left", va="top")
        ax_eq.axhline(0.0, color=GRID, linewidth=1.0, zorder=0)
        ax_dd.axhline(0.0, color=GRID, linewidth=1.0, zorder=0)
        ax_eq.set_title(f"exp_{exp}", color=INK, fontsize=11, loc="left")
        # Место справа под подписи итогового PnL.
        ax_eq.margins(x=0.10)
    axes[0][0].set_ylabel("PnL от старта, %", color=MUTED, fontsize=10)
    axes[1][0].set_ylabel("просадка, %", color=MUTED, fontsize=10)
    for ax in (axes[0][0], axes[1][0]):
        ax.yaxis.set_major_formatter(
            matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:+.0f}%"))
    handles, labels = axes[0][0].get_legend_handles_labels()
    # Высота подвала под легенду зависит от числа рядов: 18 серий не помещаются в
    # тот же зазор, что 8.
    ncol = 4 if len(labels) <= 10 else 5
    rows = -(-len(labels) // ncol)
    foot = 0.05 + 0.028 * rows
    fig.legend(handles, labels, frameon=False, fontsize=8.5, labelcolor=INK,
               ncol=ncol, loc="lower center", bbox_to_anchor=(0.5, 0.004))
    fig.suptitle(f"{label}, {kind}: {title}\n"
                 f"книга B2: {TOP_K} лонг + {TOP_K} шорт, до {N_DROP} замен на сторону"
                 " · комиссия 3 бп за сторону",
                 color=INK, fontsize=11.5, x=0.01, ha="left", va="top")
    fig.tight_layout(rect=(0, foot, 1, 0.93))
    fig.savefig(dst, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def plot_window(window: str, dst: Path) -> None:
    """Шесть серий: три набора допуска на два комбайнера, один фит на всём трейне."""
    data = curves(window)

    def draw(ax_eq, ax_dd, exp, col, ends):
        for lib in LIBS:
            for arm in ARMS:
                series = data.get((exp, lib, arm, MODE))
                if series is None:
                    continue
                _draw(ax_eq, ax_dd, series, color=LIB_COLOR[lib], style=ARM_STYLE[arm],
                      width=LINE_WIDTH, alpha=1.0, ends=ends,
                      label=f"{LIB_LABEL[lib]} · {arm}" if col == 0 else None)

    _frame(window, data, "обучение на 2013–2022 одним фитом, модель заморожена", dst, draw)


def plot_modes(window: str, dst: Path) -> None:
    """Восемнадцать серий: те же пары плюс три режима обучения комбайнера.

    `single` — один фит на всём трейне; `stepwise_mean` — трейн нарезан окнами train/tune
    со сдвигом, знаки и веса усреднены по всем окнам; `stepwise_last` — фит последнего
    окна. Режим кодируется толщиной и прозрачностью, чтобы цвет остался за набором, а
    штрих — за комбайнером.
    """
    data = curves(window, MODES)

    def draw(ax_eq, ax_dd, exp, col, ends):
        for lib in LIBS:
            for arm in ARMS:
                for mode in MODES:
                    series = data.get((exp, lib, arm, mode))
                    if series is None:
                        continue
                    name = None
                    if col == 0:
                        name = f"{LIB_LABEL[lib]} · {arm} · {mode}"
                    # Подписи концов только у основного режима: восемнадцать ярлыков
                    # у правого края нечитаемы.
                    _draw(ax_eq, ax_dd, series, color=LIB_COLOR[lib],
                          style=ARM_STYLE[arm], width=MODE_WIDTH[mode],
                          alpha=MODE_ALPHA[mode], label=name,
                          ends=ends if mode == MODE else None)

    _frame(window, data, "три режима обучения комбайнера на трейне 2013–2022", dst, draw)


def table(window: str) -> pd.DataFrame:
    """Метрики окна из metrics.json каждого прогона, все режимы обучения."""
    rows = []
    for exp in EXPS:
        for lib in LIBS:
            path = EXPERIMENTS / f"exp_{exp}" / window / f"selected_{lib}" / "metrics.json"
            if not path.is_file():
                continue
            payload = json.loads(path.read_text())
            for arm, modes in payload["results"].items():
                for mode in MODES:
                    head = modes.get(mode)
                    if head is None:
                        continue
                    rows.append({"exp": exp, "библиотека": LIB_LABEL[lib],
                                 "комбайнер": arm, "режим": mode,
                                 "PnL_%": head["net_pnl"] * 100.0,
                                 "Sharpe": head["sharpe"], "Calmar": head["calmar"],
                                 "MDD_%": head["max_drawdown"] * 100.0})
    return pd.DataFrame(rows)


def main() -> None:
    dst = EXPERIMENTS / "exp_909_910"
    dst.mkdir(parents=True, exist_ok=True)
    for window in WINDOWS:
        tag = window.removeprefix("wf_").removesuffix("_k3")
        if not (EXPERIMENTS / f"exp_{EXPS[0]}" / window).is_dir():
            print(f"пропуск {window}: нет каталога")
            continue
        plot_window(window, dst / f"wf_{tag}_k3_equity_drawdown.png")
        frame = table(window)
        frame.to_csv(dst / f"wf_{tag}_k3_metrics.csv", index=False)
        print(f"\n=== {WINDOWS[window][0]} ({WINDOWS[window][1]}) "
              f"· {TOP_K} лонг + {TOP_K} шорт, drop {N_DROP} ===")
        print(frame[frame["режим"] == MODE].drop(columns="режим")
              .to_string(index=False, float_format=lambda v: f"{v:+.2f}"))


if __name__ == "__main__":
    main()
