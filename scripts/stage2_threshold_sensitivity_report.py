#!/usr/bin/env python
"""Чувствительность порогов допуска стадии 2: таблицы, рисунки и report.md.

Скрипт ничего не считает заново по отчётам стадии 2: он читает CSV, которые
написал `stage2_threshold_sensitivity.py`, и кривую по K из артефактов exp33
(они заморожены и только читаются).

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/stage2_threshold_sensitivity_report.py
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "experiments" / "stage2_thresholds"
EXP33 = ROOT / "experiments" / "exp33_feature_pruning"

# Значения, которые пороги принимают в четырёх пресетах run_stage2.py; на
# рисунках они отмечены вертикалью, в таблицах — колонкой «на пресете».
PRESET_MARKS: dict[str, tuple[float, ...]] = {
    "tstat": (2.0, 3.0), "fdr_q": (0.10, 0.15, 0.25), "roll_v1": (0.55, 0.60),
    "stab9y_year": (0.6,), "stab9y_roll": (0.55,), "autocorr": (0.7, 0.8),
    "dsr": (0.1, 0.5, 0.95), "adf": (0.25, 0.5),
}
AXIS_TITLE = {
    "tstat": "|t_NW| (t-gate)", "fdr_q": "BH-FDR q", "roll_v1": "IC-stability V1: roll",
    "stab9y_year": "stab9y: доля лет", "stab9y_roll": "stab9y: roll (скрытый)",
    "autocorr": "ранговая автокорреляция", "dsr": "Deflated Sharpe", "adf": "ADF frac_pass",
}
# Разрешающая способность окна допуска 2023-2024, П-17: SE(средний RankIC) = 0.1423/sqrt(n).
SE_RANKIC_VAL = 0.1423 / np.sqrt(508)


# ---------------------------------------------------------------------------
# Форма кривой
# ---------------------------------------------------------------------------

def curve_shape(curves: pd.DataFrame) -> pd.DataFrame:
    """Ступенька или полого: крупнейший скачок сетки и обвал у пресетного узла.

    Сетка каждой оси переупорядочивается от самого мягкого значения к самому
    строгому — у `fdr_q` строже значит МЕНЬШЕ, у остальных больше. Дальше:
    `drop_into_preset` — сколько кандидатов теряется при переходе на пресетное
    значение с одного узла помягче, `drop_out_of_preset` — сколько потеряется на
    следующем шаге в строгую сторону, `max_step` — крупнейший обвал по всей
    сетке. Всё в долях максимума оси.
    """
    rows = []
    base = curves[curves["base"] == "ensemble"]
    for (exp, axis), sub in base.groupby(["exp", "axis"]):
        sub = sub.sort_values("value", ascending=(axis != "fdr_q"))
        n = sub["n_admitted"].values.astype(float)
        v = sub["value"].values
        total = n.max() if n.max() > 0 else 1.0
        drops = -np.diff(n)
        i_max = int(np.argmax(drops)) if len(drops) else 0
        for mark in PRESET_MARKS[axis]:
            j = int(np.argmin(np.abs(v - mark)))
            rows.append({
                "exp": exp, "axis": axis, "preset_value": mark,
                "n_at_preset": int(n[j]), "n_max": int(n.max()),
                "drop_into_preset": float(drops[j - 1] / total) if j > 0 else 0.0,
                "drop_out_of_preset": float(drops[j] / total) if j < len(drops) else 0.0,
                "max_step": float(drops.max() / total) if len(drops) else 0.0,
                "max_step_at": float(v[i_max]) if len(drops) else float("nan"),
            })
    return pd.DataFrame(rows)



# ---------------------------------------------------------------------------
# Рисунки
# ---------------------------------------------------------------------------

def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def fig_curves(curves: pd.DataFrame, out: Path) -> None:
    """Восемь осей, семь популяций: доля допущенных от популяции."""
    plt = _plt()
    axes_order = list(AXIS_TITLE)
    fig, grid = plt.subplots(2, 4, figsize=(17, 8))
    base = curves[curves["base"] == "ensemble"]
    exps = sorted(base["exp"].unique())
    colors = plt.cm.viridis(np.linspace(0, 0.9, len(exps)))
    for ax, axis in zip(grid.ravel(), axes_order):
        sub_axis = base[base["axis"] == axis]
        for color, exp in zip(colors, exps):
            s = sub_axis[sub_axis["exp"] == exp].sort_values("value")
            denom = s["n_admitted"].max() or 1
            ax.plot(s["value"], s["n_admitted"] / denom, color=color, lw=1.4,
                    label=f"exp_{exp}")
        for mark in PRESET_MARKS[axis]:
            ax.axvline(mark, color="crimson", ls="--", lw=0.9, alpha=0.7)
        mode = sub_axis["mode"].iloc[0]
        ax.set_title(f"{AXIS_TITLE[axis]}\n({mode})", fontsize=9)
        ax.set_ylim(-0.03, 1.05)
        ax.grid(alpha=0.25)
        if axis == "dsr":
            ax.set_xscale("symlog", linthresh=1e-4)
            ax.set_xlim(0, 1)
    grid.ravel()[0].set_ylabel("допущено / максимум по оси")
    grid.ravel()[4].set_ylabel("допущено / максимум по оси")
    grid.ravel()[0].legend(fontsize=7, ncol=2)
    fig.suptitle("Кривая допуска по каждому порогу; красная вертикаль — значение пресета",
                 fontsize=11)
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)


def fig_presets(presets: pd.DataFrame, out: Path) -> None:
    """Четыре пресета в общих координатах на семи популяциях."""
    plt = _plt()
    d = presets[presets["stab9y_span"] == "full"]
    piv = d.pivot(index="exp", columns="preset", values="n_admitted")
    order = ["ensemble", "research_relaxed", "paper_strict", "strong"]
    fig, ax = plt.subplots(figsize=(11, 4.6))
    x = np.arange(len(piv.index))
    width = 0.2
    for i, preset in enumerate(order):
        ax.bar(x + (i - 1.5) * width, piv[preset].values, width, label=preset)
    ax.set_xticks(x)
    ax.set_xticklabels([f"exp_{e}\n(n={int(c)})" for e, c in
                        zip(piv.index, d.groupby("exp")["n_candidates"].first())])
    ax.set_ylabel("допущено кандидатов")
    ax.set_title("Пресеты стадии 2 на одной шкале (покандидатная конъюнкция, "
                 "оптовое правило PBO не применено)")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)


def fig_k_exp33(k_curve: pd.DataFrame, presets: pd.DataFrame, out: Path) -> None:
    """Кривая exp33 по K с облаком random-K и позициями пресетов."""
    plt = _plt()
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13, 4.8))
    ax.fill_between(k_curve["K"], k_curve["rankic_p5"], k_curve["rankic_p95"],
                    alpha=0.25, color="tab:blue", label="random-K, 5–95 %")
    ax.plot(k_curve["K"], k_curve["rankic_med"], "o-", color="tab:blue",
            label="random-K, медиана")
    ax.axhline(k_curve.attrs["full_rankic"], color="k", ls=":",
               label=f"вся библиотека K=347 ({k_curve.attrs['full_rankic']:.4f})")
    k22 = presets[(presets["exp"] == 22) & (presets["stab9y_span"] == "full")]
    lo, hi = k22["n_admitted"].min(), k22["n_admitted"].max()
    ax.axvspan(lo, hi, color="crimson", alpha=0.15,
               label=f"пресеты на exp_22: K={lo}…{hi}")
    ax.set_xscale("log")
    ax.set_xlabel("K, размер библиотеки")
    ax.set_ylabel("средний дневной RankIC на VAL")
    ax.set_title("exp33: кривая по K (арм equal_rank)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.25)

    ax2.plot(k_curve["K"], k_curve["rankic_p95_minus_p5"] / SE_RANKIC_VAL, "o-",
             color="tab:red")
    ax2.axhline(1.0, color="k", ls="--", lw=1,
                label="разброс = 1 SE окна допуска")
    ax2.axvspan(lo, hi, color="crimson", alpha=0.15)
    ax2.set_xscale("log")
    ax2.set_xlabel("K, размер библиотеки")
    ax2.set_ylabel("разброс random-K (p95−p5), в SE")
    ax2.set_title("Цена уменьшения K: разброс состава")
    ax2.legend(fontsize=8)
    ax2.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)


# ---------------------------------------------------------------------------
# exp33
# ---------------------------------------------------------------------------

def exp33_k_curve() -> pd.DataFrame:
    """Кривая random-K из замороженных артефактов exp33; ничего не пересчитывается."""
    z2 = pd.read_csv(EXP33 / "z2_primary" / "metrics.csv")
    r = z2[(z2["arm"] == "equal_rank") & (z2["rule"] == "random")]
    g = r.groupby("K")
    out = pd.DataFrame({
        "n_sets": g.size(),
        "rankic_med": g["mean_rankic"].median(),
        "rankic_p5": g["mean_rankic"].quantile(0.05),
        "rankic_p95": g["mean_rankic"].quantile(0.95),
        "pnl_med": g["net_pnl"].median(),
        "pnl_p5": g["net_pnl"].quantile(0.05),
        "pnl_p95": g["net_pnl"].quantile(0.95),
    }).reset_index()
    z1 = pd.read_csv(EXP33 / "z1_control" / "metrics.csv")
    full = z1[(z1["arm"] == "equal_rank") & (z1["rule"] == "full")].iloc[0]
    out["rankic_share_of_full"] = out["rankic_med"] / float(full["mean_rankic"])
    out["rankic_p95_minus_p5"] = out["rankic_p95"] - out["rankic_p5"]
    out["spread_in_se"] = out["rankic_p95_minus_p5"] / SE_RANKIC_VAL
    out.attrs["full_rankic"] = float(full["mean_rankic"])
    out.attrs["full_pnl"] = float(full["net_pnl"])
    return out


# ---------------------------------------------------------------------------
# report.md
# ---------------------------------------------------------------------------

def _md(df: pd.DataFrame, floatfmt: str = "{:.4g}") -> str:
    body = df.copy()
    for c in body.columns:
        if pd.api.types.is_float_dtype(body[c]):
            body[c] = body[c].map(
                lambda v: "—" if pd.isna(v) else floatfmt.format(0.0 if v == 0 else v))
    head = "| " + " | ".join(str(c) for c in body.columns) + " |"
    sep = "|" + "|".join("---" for _ in body.columns) + "|"
    lines = [head, sep]
    for _, row in body.iterrows():
        lines.append("| " + " | ".join(str(v) for v in row.values) + " |")
    return "\n".join(lines)


def build_report(tab: dict[str, pd.DataFrame], k_curve: pd.DataFrame) -> str:
    base, attr = tab["baseline"], tab["attribution"]
    presets, pattr, shape = tab["presets"], tab["preset_attribution"], tab["shape"]

    ens = attr[attr["base"] == "ensemble"]
    exclusive = (ens[ens["in_conjunction"]]
                 .pivot(index="gate", columns="exp", values="n_added_if_dropped")
                 .astype(int).reset_index())
    would_remove = (ens[~ens["in_conjunction"]]
                    .pivot(index="gate", columns="exp", values="n_removed_if_added")
                    .astype(int).reset_index())
    fdr_slice = (tab["fdr_m"][tab["fdr_m"]["exp"] == 22]
                 .pivot(index="fdr_q", columns="m_source", values="n_admitted")
                 .reset_index()[["fdr_q", "submitted", "clusters", "programs"]])
    shape22 = (shape[shape["exp"] == 22]
               [["axis", "preset_value", "n_at_preset", "n_max",
                 "drop_into_preset", "drop_out_of_preset", "max_step", "max_step_at"]])
    preset_excl = (pattr[(pattr["exp"] == 22) & (pattr["stab9y_span"] == "full")
                        & pattr["in_conjunction"]]
                   .pivot(index="gate", columns="preset",
                          values="n_added_if_dropped").reset_index()
                   [["gate", "research_relaxed", "ensemble", "strong", "paper_strict"]])
    p_piv = presets.pivot(index=["preset", "stab9y_span"], columns="exp",
                          values="n_admitted").reset_index()
    ps = presets[presets["preset"] == "paper_strict"][
        ["exp", "n_admitted", "pool_pbo", "pool_pbo_pass", "n_admitted_as_coded"]]
    k22 = presets[(presets["exp"] == 22) & (presets["stab9y_span"] == "full")]
    k_lo, k_hi = int(k22["n_admitted"].min()), int(k22["n_admitted"].max())
    k_all = presets[presets["stab9y_span"] == "full"]["n_admitted"]
    n_rec = int(base[base["variant"] == "full"]["n_candidates"].sum())

    return f"""# Чувствительность порогов допуска стадии 2

Отбор стадии 2 держится на восьми числовых порогах, собранных в четыре пресета.
Пресеты калибровались в разное время под разные задачи, и сводного замера, что
каждый порог делает, до сих пор не было. Здесь он сделан: конъюнкция допуска
пересчитана по сохранённым отчётам семи прогонов (exp_22…exp_27, exp_30,
{n_rec} покандидатных записей), без единой повторной симуляции.

Из восьми порогов на решение влияют три. Ни один из трёх не назначался как
порог: первый живёт дефолтом в сигнатуре функции и в CLI отсутствует, второй
работает только благодаря стороннему решению о множественности, третий —
единственный, который и стоит в пресете, и что-то отсекает. Остальные пять либо
не касаются решения вовсе, либо обнулили бы библиотеку, если бы их включили.

## 1. Почему этим числам можно верить

Каждый гейт собирается заново из СЫРОЙ величины: `ic_tstat_nw`,
`ic_roll_pos_frac`, `ic_year_sign_frac_full`, `rank_autocorr`, `deflated_sharpe`.
Сохранённые булевы флаги (`ic_tstat_pass`, `fdr_pass`, `dsr_pass`) не читаются
нигде: они посчитаны при порогах своего прогона, и кривая по ним показала бы один
и тот же порог семь раз. BH-FDR не покандидатный, поэтому при каждом значении q
он пересчитывается совместно по всей популяции через `pool.bh_fdr`.

Проверка одна: при порогах, записанных в самом отчёте, пересчёт обязан выдать
ровно тот список факторов, который прогон сохранил.

**Таблица 1. Сверка пересчёта с сохранёнными библиотеками.** `admitted_params` —
пересчёт при порогах прогона, `saved_hard_admitted` — что прогон записал,
`only_saved` и `only_recomputed` — расхождения в каждую сторону.
`admitted_ensemble` — тот же пересчёт, но при пресете `ensemble` дословно.

{_md(base)}

Совпадение точное на всех восьми строках, включая пресет `strong` на его
собственном отчёте `stage2_report_strong.json`. Пороги можно двигать.

Заодно в таблице видно, что прогоны exp_22…exp_27 считались с
`--tstat-gate 1.0`. Такого значения нет ни в одном пресете, в `ensemble` стоит
2.0. При этом колонки `admitted_params` и `admitted_ensemble` совпадают на всех
семи популяциях: удвоение порога t не меняет судьбу ни одного кандидата. Почему
так, разбирается в §2.

## 2. Из восьми порогов решают три

Порог считается решающим, если его снятие кого-то допускает: сколько кандидатов
добавится в библиотеку, если убрать из конъюнкции именно этот гейт, оставив
остальные на месте.

**Таблица 2. Эксклюзивный вклад гейтов, база `ensemble`.** В ячейке — сколько
кандидатов допустилось бы дополнительно, если снять этот гейт. Ноль означает, что
всех, кого он отсекает, отсекает заодно кто-то ещё.

{_md(exclusive)}

Порог t отсекает эксклюзивно ноль кандидатов на всех семи популяциях. Причина в
арифметике BH: при q=0.25 и m=7268 граница для 347-го по возрастанию p-значения
равна 0.25·347/7268 ≈ 0.0119, что при двустороннем тесте отвечает |t| ≈ 2.51.
Фактическая отсечка на exp_22 — 2.46: кандидата с меньшим модулем t через BH не
проходит ни одного. Порог t=2.0 стоит ниже пола, который FDR ставит сам, и до
2.4 кривая допуска по t плоская.

Стабильность внутри окна допуска (`roll_v1`) отсекает эксклюзивно ноль или одного
кандидата. Гейт утечки формально даёт 0–1, но у него нет порога: он безусловный
по П-6, двигать там нечего.

Остаются три: FDR (1–49 кандидатов), доля лет `stab9y_year` (7–18) и скользящая
компонента `stab9y_roll` (2–15).

Зеркальный вопрос для тех величин, которые считаются, печатаются, но в
конъюнкцию не входят: сколько допущенных ушло бы, если вернуть их в конъюнкцию
при том пороге, который печатает отчёт.

**Таблица 3. Цена возврата диагностических величин в конъюнкцию, база
`ensemble`.** В ячейке — сколько допущенных ушло бы из библиотеки.

{_md(would_remove)}

DSR при пресетном пороге снёс бы библиотеку целиком: 347 из 347 на exp_22, 367
из 368 на exp_23. `deflated_sharpe` в этих отчётах практически нулевой: медиана
0.0000, максимум 0.047 на exp_22 и 0.178 на exp_30, при самом мягком пресетном
пороге 0.1. В П-9 записано, что маржинальный отсев DSR равен нулю; это верно
ровно потому, что DSR выведен из конъюнкции. Вооружить его при любом пресетном
значении — значит допускать ноль факторов.

## 3. Ни один из трёх решающих порогов не назначался осознанно

`stab9y_roll` — это аргумент `roll_pos_frac=0.55` в сигнатуре
`pool.cross_span_ic_stability`. `run_stage2.py` его не передаёт, ключа в CLI нет,
ни в один пресет он не входит. При этом он стоит в жёсткой конъюнкции при любом
пресете и отсекает эксклюзивно 2–15 кандидатов, на exp_30 — больше, чем FDR.

FDR связывает благодаря П-9: множественность там считается по числу испробованных
программ, а не по числу выживших элит. Разница видна, если подставить в m все три
кандидатуры.

**Таблица 4. Допуск на exp_22 при разных источниках m у BH-FDR.** `submitted` —
число поданных p-значений (734, прежнее поведение `bh_fdr` без аргумента),
`clusters` — число корреляционных кластеров (416), `programs` — число
испробованных программ прогона (7268, действующее правило П-9).

{_md(fdr_slice)}

При m по поданным p-значениям и по кластерам BH насыщается уже при q ≈ 0.075:
выше он держит 379 допущенных и не отсекает никого сверх остальных условий.
Только m по числу программ оставляет FDR работающим на всём диапазоне q. При
прежнем m единственный содержательный статистический гейт контура был бы
декоративен.

Столбцы `submitted` и `clusters` совпадают не случайно: `pool.bh_fdr` берёт
`m_eff = max(m, n)`, где n — число поданных p-значений. 416 кластеров ниже 734
поданных, поэтому вариант «множественность по кластерам» этой функцией физически
невыразим.

Третий, `stab9y_year`, — единственный из решающих, который стоит в явном ключе
`--full-span-year-frac` и был выбран человеком.

## 4. Сдвиг порога: где ступенька, а где полого

Решающий порог ещё не значит критичный. Важно, стоит ли он на скоплении
кандидатов: если да, сдвиг на один шаг стоит десятков факторов, если нет —
единиц.

**Таблица 5. Форма кривой допуска у пресетных значений, exp_22.**
`drop_into_preset` — доля популяции, теряемая при переходе на пресетное значение
с соседнего узла помягче; `drop_out_of_preset` — то же на следующем шаге в
строгую сторону; `max_step` и `max_step_at` — крупнейший обвал по всей сетке и
где он стоит. Все доли — от максимума своей оси.

{_md(shape22)}

- `stab9y_year` ступенчат по природе: величина дискретна (знаменатель 8–11 лет),
  и допуск меняется скачками между уровнями. Пресетное 0.6 стоит на полке
  шириной 0.55…0.625, зажатой двумя обрывами: 362 допущенных при 0.525, 347 на
  всей полке, 329 при 0.65. Один дискретный уровень в любую сторону стоит 15–18
  факторов, и полка узкая: здесь выбор значения решает.
- `stab9y_roll` стоит на изломе: 352 при 0.45–0.50, 347 при 0.55, 341 при 0.575,
  333 при 0.60, 212 при 0.80. Ослаблять почти некуда, ужесточение стоит примерно
  по 7 факторов на каждые 0.025.
- `fdr_q` идёт полого по всей сетке: 237 допущенных при q=0.001, 379 при q=1.0.
  Полностью снятый FDR добавил бы к текущим 347 всего 32 фактора, а внутри
  пресетного диапазона 0.10…0.25 цена выбора — 26 факторов, около восьми
  процентов библиотеки.
- `tstat` плоский до 2.4, `roll_v1` — до 0.70: оба пресетных значения лежат в
  плоской части.
- `dsr` обрывается в первом же узле: 347 при 0, 115 при 0.0001, 0 при 0.05.
- `adf` плоский до 0.5, потому что второе условие гейта (`median_p < 0.05`)
  отсекает независимо от доли.

Полные кривые по всем восьми осям и семи популяциям — `curves.csv` и
`fig_curves.png`.

## 5. Пресет переставляет решающий гейт

Внутри разных пресетов работу делают разные гейты.

**Таблица 6. Эксклюзивный вклад гейтов внутри каждого пресета, exp_22.** Прочерк
означает, что гейта в конъюнкции этого пресета нет.

{_md(preset_excl)}

В `research_relaxed` и `ensemble` решает FDR, а порог t не отсекает никого. В
`paper_strict` FDR из конъюнкции убран, и всю работу берёт на себя тот же самый
порог t, теперь равный 3.0: 168 эксклюзивно отсечённых. В `strong` наоборот:
довооружённый `hlz` требует |t| ≥ 3.0, что жёстче FDR-отсечки, поэтому
декоративным становится сам FDR при q=0.15, а решают `hlz`, `autocorr` и `sign`.

Поэтому «сдвинуть порог t» без указания пресета — не инструкция: в `paper_strict`
это меняет судьбу 168 кандидатов, в трёх остальных пресетах — ни одного.

**Таблица 7. Сколько допускает каждый пресет на каждой популяции.** Строка
`strong / fit` — точный расчёт (доля лет stab9y только по годам обучения),
`strong / full` — приближение по полному промежутку fit+V1.

{_md(p_piv)}

Точная и приближённая версии `strong` на exp_22 дают 263 против 270, то есть
2.6 %: на остальных шести популяциях строка `strong / full` завышает допуск
примерно на эту величину. Весь разброс между пресетами — от {int(k_all.min())} до
{int(k_all.max())} факторов. Пороги `dsr` и `adf`, которыми пресеты формально
отличаются друг от друга, в допуске не участвуют ни в одном из четырёх.

## 6. Два пресета не делают того, что написано на упаковке

`paper_strict` — единственный пресет с оптовым правилом: если пуловый PBO не
конечен или не ниже 0.5, допускается ноль независимо от покандидатных порогов.

**Таблица 8. `paper_strict`: покандидатный допуск против того, что выдаёт
скрипт.** `n_admitted` — конъюнкция порогов, `n_admitted_as_coded` — результат
после оптового правила.

{_md(ps)}

На шести популяциях из семи `paper_strict` допускает ноль. Причина — NaN в
`pool_pbo`, при том что покандидатная конъюнкция пропускает 152–332 фактора.
Матрица дневных IC перед CSCV
проходит `dropna(how="any")`, и если после этого остаётся меньше двух колонок или
меньше сорока строк, величина не считается, а `pbo_pass` при NaN равен False.
Порог 0.5 у PBO в таком раскладе не измеряется вообще: сдвигать его бессмысленно,
пока сама величина не конечна.

Второй случай — DSR из §2. Пресет `research_relaxed` объявляет `dsr_gate=0.5`,
`paper_strict` — 0.95, но оба значения существуют только в подписи отчёта: в
конъюнкции DSR нет, а если бы был, библиотека была бы пуста.

## 7. Всё это происходит там, где размер библиотеки ещё ничего не стоит

Библиотека exp33 — это ровно допущенный набор exp_22: 347 fid'ов из 347
совпадают, с остальными шестью популяциями пересечение нулевое. Поэтому кривая по
K переносится только на exp_22; для остальных прогонов K — это размер, а не точка
на кривой.

**Таблица 9. Что покупает размер библиотеки (exp33, арм `equal_rank`).**
`rankic_share_of_full` — какую долю RankIC полной библиотеки (K=347) держит
медианный случайный набор размера K; `spread_in_se` — разброс между случайными
наборами одного K (p95−p5), выраженный в SE окна допуска (0.00631 на 508 барах,
П-17).

{_md(k_curve.drop(columns=["pnl_med", "pnl_p5", "pnl_p95"]))}

Четыре пресета дают на exp_22 K от {k_lo} до {k_hi} (точный `strong` — 263;
`paper_strict` как написан — ноль, но по причине пулового PBO, а не размера). Весь
диапазон лежит правее K=260, где медианный случайный набор держит 99.8 % RankIC
полной библиотеки при разбросе 0.28 SE. Граница «разброс дороже одного SE»
проходит между K=50 и K=100, а заметная потеря самого уровня начинается ниже
K=30: 97.6 % при K=30, 93.1 % при K=15, 82.6 % при K=5.

Спор о том, ставить t=2.0 или 3.0 и q=0.10 или 0.25, идёт при запасе по K
примерно в три раза. Ужесточение порогов до K=100 оставляет разброс состава на 0.68 SE.
На остальных шести популяциях пресеты дают от {int(k_all.min())} до
{int(k_all.max())} факторов, и самые строгие комбинации (`strong` на exp_30 — 101,
на exp_25/26/27 — 121–124) уже подходят к этой границе.

## 8. Что осталось неизмеренным

- Пороги не переназначались. Измерено, что каждый из них делает, а не каким он
  должен быть; выбор — предмет отдельной предрегистрации.
- `strong` посчитан точно только на exp_22. На шести остальных доля лет stab9y
  взята по полному промежутку fit+V1, и это верхняя граница допуска; замер
  смещения на exp_22 — 7 кандидатов, 2.6 %.
- `pool_pbo` взят из отчёта как есть. Его пересчёт требует матрицы дневных рядов
  IC, которой в отчёте нет, поэтому порог 0.5 у PBO в сетку не вошёл.
- Окно допуска 2023–2024 — окно разработки, а не свидетельское; сами отчёты
  стадии 2 отмечают это полем `selection_span_status`. Числа описывают устройство
  отбора, а не качество факторов.
- У гейтов `leak` и `sign` порогов нет, поэтому у них есть столбец отсева и нет
  кривой.

## 9. Файлы

| файл | что внутри |
|---|---|
| `baseline.csv` | таблица 1: сверка пересчёта с сохранёнными библиотеками |
| `attribution.csv` | таблицы 2 и 3: отсев и эксклюзивный вклад каждого гейта |
| `curves.csv` | допуск как функция одного порога при остальных на базе |
| `curve_shape.csv` | таблица 5: обвал у пресетного узла и крупнейший скачок сетки |
| `fdr_m_slice.csv` | таблица 4: сетка q против источника m |
| `presets.csv`, `preset_attribution.csv` | таблицы 6, 7 и 8 |
| `fig_curves.png` | кривые допуска, восемь осей на семи популяциях |
| `fig_presets.png` | четыре пресета в общих координатах |
| `fig_k_exp33.png` | кривая exp33 по K и позиция пресетов на ней |
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="отчёт о чувствительности порогов стадии 2")
    ap.parse_args(argv)

    tab = {name: pd.read_csv(OUT_DIR / f"{name}.csv") for name in
           ("baseline", "attribution", "curves", "fdr_m_slice", "presets",
            "preset_attribution")}
    tab["fdr_m"] = tab.pop("fdr_m_slice")
    tab["shape"] = curve_shape(tab["curves"])
    tab["shape"].to_csv(OUT_DIR / "curve_shape.csv", index=False)

    k_curve = exp33_k_curve()
    fig_curves(tab["curves"], OUT_DIR / "fig_curves.png")
    fig_presets(tab["presets"], OUT_DIR / "fig_presets.png")
    fig_k_exp33(k_curve, tab["presets"], OUT_DIR / "fig_k_exp33.png")

    (OUT_DIR / "report.md").write_text(build_report(tab, k_curve))
    print(f"wrote {OUT_DIR}/report.md, curve_shape.csv и три рисунка")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
