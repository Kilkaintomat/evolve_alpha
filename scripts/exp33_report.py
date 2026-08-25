#!/usr/bin/env python
"""exp33: первичный вердикт, контрасты с BH-FDR и сборка report.md.

Первичное сравнение ровно одно (§13): `icir-30` против 499 `random-30` на арме
`equal_rank`, средний дневной RankIC на VAL. Односторонние Monte Carlo p-values
плюс перцентильный CI среднего дневной разности из moving-block bootstrap; исход
объявляется преимуществом только при выполнении ОБОИХ условий.

Контрасты §14 разложены на три заранее определённые семьи, и BH-FDR q=0.05
применяется к каждой отдельно. Первичное сравнение в FDR не входит.

Скрипт ничего не считает заново: он читает `metrics.csv`, `rankic_daily.csv`,
`influence/` и `ledger.jsonl` стадий. Панель и окружение ему не нужны.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/exp33_report.py --verdict-only
    PYTHONPATH=src .venv/bin/python scripts/exp33_report.py
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd

import exp33_feature_sets as fs
from factor_research import exp_stats

Q = 0.05
PRIMARY_SETS = 500          # 1 + 499, знаменатель Monte Carlo p-value (§13)


# ---------------------------------------------------------------------------
# чтение стадий
# ---------------------------------------------------------------------------

def load_rankic() -> pd.DataFrame:
    """Дневные RankIC всех опубликованных атомов в одной широкой матрице."""
    frames = []
    for stage in ("z1", "z2", "z3", "z4", "z5"):
        path = fs.STAGE_DIR[stage] / "rankic_daily.csv"
        if path.is_file():
            frames.append(pd.read_csv(path, parse_dates=["begin"]).set_index("begin"))
    if not frames:
        raise SystemExit("нет ни одного rankic_daily.csv — сначала посчитай стадии")
    out = pd.concat(frames, axis=1)
    return out.loc[:, ~out.columns.duplicated()]


def load_metrics() -> pd.DataFrame:
    frames = []
    for stage in ("z1", "z2", "z3", "z4", "z5"):
        path = fs.STAGE_DIR[stage] / "metrics.csv"
        if path.is_file():
            frames.append(pd.read_csv(path))
    out = pd.concat(frames, ignore_index=True)
    return out.drop_duplicates(subset="atom_id", keep="first").set_index("atom_id")


def aid(arm: str, sid: str) -> str:
    return f"{arm}__{sid}"


def _atom_series(rankic: pd.DataFrame, arm: str, sid: str) -> pd.Series | None:
    """Дневной RankIC атома, либо None если атом вырожден.

    Различаются два разных NaN, и смешивать их нельзя:

    * ВСЕ 508 баров NaN — скор атома константен по именам, дневной Spearman не
      определён ни на одном баре. Так ведёт себя ElasticNet, у которого
      `alpha/alpha_max > 1` обнулил все коэффициенты (§17.1 этот механизм
      предвидит). Это не фолбэк в `ic_blend`, поэтому §6 не нарушен;
    * ЧАСТЬ баров NaN — это был бы бар с менее чем шестью именами, то есть
      нарушение предпосылки, которую З-0 проверил и не нашёл. Такое молча
      пропускать нельзя.
    """
    col = aid(arm, sid)
    if col not in rankic.columns:
        raise SystemExit(f"нет дневного RankIC для {col}")
    s = rankic[col]
    n_na = int(s.isna().sum())
    if n_na == len(s):
        return None
    if n_na:
        raise SystemExit(f"{col}: {n_na} баров с NaN из {len(s)} — это не вырождение "
                         f"скора, а бары с <6 именами; см. reliability.json")
    return s


def _series(rankic: pd.DataFrame, arm: str, sid: str) -> pd.Series:
    """То же, но атом обязан быть определён (первичное сравнение, семьи 1 и 3)."""
    s = _atom_series(rankic, arm, sid)
    if s is None:
        raise SystemExit(f"{aid(arm, sid)}: атом вырожден, а здесь он обязателен")
    return s


def _random_mean(rankic: pd.DataFrame, arm: str, k: int, n_seeds: int) -> pd.Series | None:
    """Средний дневной RankIC случайного уровня; None, если хоть один сид вырожден.

    Усреднять по выжившим сидам нельзя: вырождение ElasticNet зависит от того,
    какие фичи попали в набор, поэтому «сиды, где он не выродился» — это уже
    отобранная, а не случайная база сравнения.
    """
    cols = [_atom_series(rankic, arm, fs.set_id("random", k, s)) for s in range(n_seeds)]
    if any(c is None for c in cols):
        return None
    return pd.concat(cols, axis=1).mean(axis=1)


def degenerate_atoms(rankic: pd.DataFrame) -> list[str]:
    """Атомы с константным скором на всём окне: дневной RankIC не определён."""
    return sorted(c for c in rankic.columns if rankic[c].isna().all())


def _val_indices(n: int) -> np.ndarray:
    return exp_stats.block_index_matrix(n, block=fs.BOOT_BLOCK, n_boot=fs.VAL_BOOT_N,
                                        seed=fs.VAL_BOOT_SEED)


# ---------------------------------------------------------------------------
# первичный вердикт (§13)
# ---------------------------------------------------------------------------

def primary_verdict() -> dict:
    """`icir-30` против 499 `random-30` на equal_rank; пишет z2_primary/primary_verdict.json."""
    rankic = load_rankic()
    icir = _series(rankic, "equal_rank", fs.set_id("icir", fs.PRIMARY_K))
    random_cols = [_series(rankic, "equal_rank", fs.set_id("random", fs.PRIMARY_K, s))
                   for s in range(fs.PRIMARY_SEEDS)]
    random_mat = pd.concat(random_cols, axis=1)

    t_icir = float(icir.mean())
    t_random = random_mat.mean(axis=0).to_numpy()
    p_plus = float((1 + int((t_random >= t_icir).sum())) / PRIMARY_SETS)
    p_minus = float((1 + int((t_random <= t_icir).sum())) / PRIMARY_SETS)

    d = icir - random_mat.mean(axis=1)
    boot = exp_stats.block_bootstrap_mean(d.to_numpy(), _val_indices(len(d)))

    if p_plus <= 0.05 and boot["ci95_low"] > 0:
        outcome = "преимущество отбора обнаружено"
    elif p_minus <= 0.05 and boot["ci95_high"] < 0:
        outcome = "отбор вредит"
    else:
        outcome = "преимущество не обнаружено"

    payload = {
        "comparison": "icir_K30 против 499 random_K30, арм equal_rank, VAL, средний дневной RankIC",
        "T_icir": t_icir,
        "T_random_mean": float(t_random.mean()),
        "T_random_p95": float(np.quantile(t_random, 0.95)),
        "n_random": int(fs.PRIMARY_SEEDS),
        "p_plus": p_plus, "p_minus": p_minus, "p_step": 1.0 / PRIMARY_SETS,
        "mean_d": boot["mean"], "ci95_low": boot["ci95_low"], "ci95_high": boot["ci95_high"],
        "bootstrap": {"block": fs.BOOT_BLOCK, "n_boot": fs.VAL_BOOT_N,
                      "seed": fs.VAL_BOOT_SEED, "n_days": boot["n_days"]},
        "outcome": outcome,
    }
    fs.write_atomic(fs.STAGE_DIR["z2"] / "primary_verdict.json",
                    json.dumps(payload, ensure_ascii=False, indent=1, default=float))
    return payload


# ---------------------------------------------------------------------------
# контрасты и BH-FDR (§14)
# ---------------------------------------------------------------------------

def _contrast(name: str, family: str, series: pd.Series, idx: np.ndarray) -> dict:
    boot = exp_stats.block_bootstrap_mean(series.to_numpy(), idx)
    return {"family": family, "contrast": name, "delta": boot["mean"],
            "ci95_low": boot["ci95_low"], "ci95_high": boot["ci95_high"],
            "p": exp_stats.block_bootstrap_null_p(series.to_numpy(), idx)}


def contrasts(rankic: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """20 селекторных, 27 interaction и 24 yetirank-контраста (§14).

    Возвращает также список interaction-ячеек, не посчитанных из-за вырожденных
    атомов: протокол правила для них не задаёт, поэтому они не считаются
    подставленным нулём, а выбывают явным списком.
    """
    idx = _val_indices(len(rankic))
    rows, skipped = [], []

    # семья 1: equal_rank, seeds 0..29
    for k in fs.K_LEVELS:
        base = _random_mean(rankic, "equal_rank", k, fs.CURVE_SEEDS)
        for rule in fs.SELECTORS:
            if rule == "icir" and k == fs.PRIMARY_K:
                continue                       # это первичное сравнение, в FDR не входит
            rows.append(_contrast(f"equal_rank {rule}-{k} - random-{k}", "selector",
                                  _series(rankic, "equal_rank", fs.set_id(rule, k)) - base, idx))

    # семья 2: interaction, общие seeds 0..9 у обеих рук
    for k in fs.PAIRED_K:
        eq = (_series(rankic, "equal_rank", fs.set_id("icir", k))
              - _random_mean(rankic, "equal_rank", k, fs.PAIRED_SEEDS))
        for arm in fs.LEARNED_ARMS:
            icir_s = _atom_series(rankic, arm, fs.set_id("icir", k))
            base = _random_mean(rankic, arm, k, fs.PAIRED_SEEDS)
            if icir_s is None or base is None:
                skipped.append(f"I[{arm},{k}]")
                continue
            rows.append(_contrast(f"I[{arm},{k}]", "interaction", icir_s - base - eq, idx))

    # семья 3: yetirank, importance против остальных правил
    for k in fs.K_LEVELS:
        imp = _series(rankic, "yetirank", fs.set_id("importance", k))
        for rule in fs.SELECTORS:
            rows.append(_contrast(f"yetirank importance-{k} - {rule}-{k}", "yetirank",
                                  imp - _series(rankic, "yetirank", fs.set_id(rule, k)), idx))
        if k in fs.PAIRED_K:
            rows.append(_contrast(f"yetirank importance-{k} - random-{k}", "yetirank",
                                  imp - _random_mean(rankic, "yetirank", k, fs.PAIRED_SEEDS), idx))
    return bh_fdr(pd.DataFrame(rows)), skipped


def bh_fdr(frame: pd.DataFrame, q: float = Q) -> pd.DataFrame:
    """BH-FDR отдельно внутри каждой семьи."""
    frame = frame.copy()
    frame["bh_reject"] = False
    for family, block in frame.groupby("family"):
        order = block["p"].sort_values().index
        m = len(order)
        thresholds = frame.loc[order, "p"].to_numpy() <= (np.arange(1, m + 1) / m) * q
        cut = np.max(np.flatnonzero(thresholds)) + 1 if thresholds.any() else 0
        frame.loc[order[:cut], "bh_reject"] = True
    return frame


# ---------------------------------------------------------------------------
# report.md
# ---------------------------------------------------------------------------

def _table(frame: pd.DataFrame, floatfmt: str = "{:.6f}") -> str:
    head = "| " + " | ".join(map(str, frame.columns)) + " |"
    rule = "|" + "|".join("---" for _ in frame.columns) + "|"
    lines = [head, rule]
    for _, row in frame.iterrows():
        cells = ["—" if isinstance(v, float) and pd.isna(v)
                 else floatfmt.format(v) if isinstance(v, float) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def build_report() -> str:
    rankic, metrics = load_rankic(), load_metrics()
    verdict = primary_verdict()
    contrast_frame, skipped = contrasts(rankic)
    contrast_frame.to_csv(fs.OUT / "contrasts.csv", index=False)
    degenerate = degenerate_atoms(rankic)

    ledger = [json.loads(ln) for ln in fs.LEDGER.read_text().splitlines() if ln.strip()]
    fp = ledger[0]["fp"]
    reliability = json.loads((fs.STAGE_DIR["z0"] / "reliability.json").read_text())
    reproduction = json.loads((fs.STAGE_DIR["z1"] / "reproduction_check.json").read_text())

    parts = ["# exp33 — влияние набора фич на комбайнеры: результаты", ""]

    parts += ["## 1. Окна и сетки", "",
              f"Книжное окно — полный VAL {fs.VAL_START}..{fs.VAL_END}, "
              f"{int(metrics['n_bars_book'].iloc[0])} баров: на нём считается B2 "
              f"top-{fs.TOP_K}/drop-{fs.N_DROP} и все портфельные метрики.",
              f"Окно RankIC — `trim_window_tail(VAL)`, "
              f"{reliability['val_rankic_bars']} баров: цель последних двух баров лежит "
              f"за границей окна (П-7). Первичная метрика считается только на нём.",
              "Композит строится на всех барах train_val: книга набирается с 2013 года и "
              "режется по net только в конце.",
              f"Баров VAL, где имён меньше шести: "
              f"{reliability['val_bars_below_6_names']} "
              f"(минимум имён в баре {reliability['val_min_names_per_bar']}).", ""]

    # Хеши читаются из sidecar-файлов, а не из первой записи журнала: у primary-атома
    # importance-хеш законно равен null (§20), и печатать его как «нет» было бы враньём.
    n_repeat = sum(1 for r in ledger if r["arm"].endswith("_repeat"))
    parts += ["## 2. Входы и отпечатки", "",
              f"- панель `{fp['panel']}`, библиотека `{fp['library']}`, "
              f"arms `{(fs.read_sha(fs.OUT / 'arms.json') or '')[:16]}`",
              f"- наборы primary "
              f"`{(fs.read_sha(fs.OUT / 'feature_sets_primary.json') or '')[:16]}`, "
              f"importance "
              f"`{(fs.read_sha(fs.OUT / 'feature_sets_importance.json') or 'нет')[:16]}`",
              f"- протокол `{fp['protocol_sha256'][:16]}`",
              f"- `{fp['eval_protocol']}`",
              f"- посчитано атомов: {len(ledger) - n_repeat} уникальных "
              f"(§10 ожидает 1064) плюс {n_repeat} повтор для гейта детерминизма", ""]

    parts += ["## 3. З-0: устойчивость отбора и структура наборов", "",
              "Spearman полного ранга между половинами FIT:", "",
              _table(pd.DataFrame([reliability["spearman_full_rank_halves"]])), "",
              f"Согласованность знака среднего IC между половинами: "
              f"{reliability['mean_ic_sign_agreement']:.3f}.",
              f"Bootstrap: блок {reliability['bootstrap']['block']}, "
              f"{reliability['bootstrap']['n_boot']} ресэмплов, "
              f"сид {reliability['bootstrap']['seed']}; пограничная зона "
              f"{reliability['bootstrap']['borderline_zone']}.",
              f"Оговорка: {reliability['bootstrap']['note']}.", ""]

    parts += ["## 4. З-1: приёмка воспроизводимости", "",
              f"Итог: **{'пройдена' if reproduction['passed'] else 'ПРОВАЛЕНА'}**.", "",
              _table(pd.DataFrame([
                  {"арм": arm, **{k: v for k, v in chk.items() if not isinstance(v, (dict, list))}}
                  for arm, chk in reproduction["checks"].items()]), "{:.3g}"), ""]

    parts += ["## 5. Первичный вердикт (§13)", "",
              f"**{verdict['outcome']}**", "",
              f"- `T(icir-30)` = {verdict['T_icir']:.6f}, среднее по 499 random-30 = "
              f"{verdict['T_random_mean']:.6f}, 95-й перцентиль = {verdict['T_random_p95']:.6f}",
              f"- `p_plus` = {verdict['p_plus']:.3f}, `p_minus` = {verdict['p_minus']:.3f} "
              f"(шаг {verdict['p_step']:.3f})",
              f"- `mean(d_t)` = {verdict['mean_d']:+.6f}, 95% CI "
              f"[{verdict['ci95_low']:+.6f}, {verdict['ci95_high']:+.6f}] "
              f"(блок {verdict['bootstrap']['block']}, "
              f"{verdict['bootstrap']['n_boot']} ресэмплов, сид {verdict['bootstrap']['seed']})",
              "", "Эквивалентность не заявляется: на 508 барах практическую эквивалентность "
              "малого эффекта надёжно установить нельзя (§12).", ""]

    curves = metrics[metrics.index.str.startswith("equal_rank__")].copy()
    curve_table = (curves.groupby(["rule", "K"])["mean_rankic"].mean().unstack("rule")
                   .sort_index(ascending=False).reset_index())
    # str, а не int: iterrows приводит смешанную строку к общему типу и вернул бы float
    curve_table["K"] = curve_table["K"].astype(int).astype(str)
    parts += ["## 6. Кривые по K, арм equal_rank", "",
              "Средний дневной RankIC; колонка `random` — среднее по наборам своего K.", "",
              _table(curve_table), ""]

    grid = metrics[metrics["rule"] == "icir"].copy()
    grid_table = (grid.pivot_table(index="arm", columns="K", values="mean_rankic")
                  .sort_index(axis=1, ascending=False))
    grid_table.columns = [f"K={int(c)}" for c in grid_table.columns]
    grid_table = grid_table.reset_index()
    parts += ["## 7. Сетка `icir-K x arm`", "", _table(grid_table), ""]

    parts += ["## 8. Контрасты и BH-FDR (q = 0.05)", ""]
    if skipped:
        parts += [f"Не посчитано interaction-ячеек: **{len(skipped)}** "
                  f"({', '.join(skipped)}) — см. раздел 10. Протокол правила для "
                  f"вырожденного скора не задаёт, поэтому они выбывают явным списком, "
                  f"а не заменяются нулём.", ""]
    for family, title in (("selector", "Семья 1 — 20 селекторных контрастов equal_rank"),
                          ("interaction", "Семья 2 — 27 interaction-контрастов `I[m,K]`"),
                          ("yetirank", "Семья 3 — 24 yetirank-контраста")):
        block = contrast_frame[contrast_frame.family == family].drop(columns="family")
        parts += [f"### {title}", "", f"Контрастов: {len(block)}, отвергнуто "
                  f"{int(block.bh_reject.sum())}.", "",
                  _table(block.sort_values("p")), ""]

    infl = []
    for stage in ("z1", "z3", "z5"):
        path = fs.STAGE_DIR[stage] / "internals.csv"
        if path.is_file():
            infl.append(pd.read_csv(path))
    if infl:
        full = pd.concat(infl, ignore_index=True)
        full = full[full["set_id"] == fs.set_id("full", fs.K_FULL)]
        cols = ["arm", "n_used", "n_eff", "hhi", "top1_share", "top5_share", "top10_share"]
        parts += ["## 9. Влияние и концентрация (§17)", "",
                  "Нативные величины разных семейств не лежат на общей шкале: `n_eff` и доли "
                  "читаются прежде всего ВНУТРИ одного арма, межмодельно — только ранги и "
                  "пересечения top-наборов. У `equal_rank` модули влияний равны, поэтому "
                  "top-10 и Spearman по модулю не определены.", "",
                  _table(full[cols].sort_values("arm")), ""]

    if degenerate:
        by_arm = {}
        for c in degenerate:
            by_arm.setdefault(c.split("__")[0], []).append(c.split("__")[1])
        parts += ["## 10. Вырожденные атомы: ElasticNet при `alpha > alpha_max`", "",
                  f"Скор константен по именам на всех {len(rankic)} барах, поэтому дневной "
                  f"Spearman не определён ни на одном из них. Всего таких атомов "
                  f"**{len(degenerate)}**, и все они принадлежат одному арму:", ""]
        for arm, sids in sorted(by_arm.items()):
            parts += [f"- `{arm}` — {len(sids)} шт.: {', '.join('`' + x + '`' for x in sorted(sids))}"]
        parts += ["",
                  "Это не фолбэк в `ic_blend`, запрещённый §6: ElasticNet обучился штатно "
                  "и сошёлся, но замороженный `alpha=1e-3` на малых наборах оказывается "
                  "ВЫШЕ `alpha_max`, и L1 обнуляет все коэффициенты. §17.1 предвидит "
                  "именно этот механизм: «если `alpha/alpha_max` велико, однофакторность "
                  "читается как эффект регуляризации, а не как прямое свойство "
                  "библиотеки». Замер: `alpha/alpha_max` = 1.201 при K=5, 1.081 при K=15 "
                  "и 0.979 при K=50, где выживает ровно один коэффициент.",
                  "",
                  "Чему равен средний дневной RankIC атома с константным скором, протокол "
                  "не определяет. Здесь такие ячейки ИСКЛЮЧЕНЫ из контрастов, а не "
                  "заменены нулём: ноль был бы утверждением, а не измерением. Случайный "
                  "уровень для арма выбывает целиком, если вырожден хотя бы один из "
                  "десяти сидов, — усреднение по выжившим сделало бы базу сравнения "
                  "отобранной, ведь вырождение зависит от того, какие фичи попали в "
                  "набор. Решение обратимо: оно затрагивает только сборку отчёта, "
                  "первичный вердикт §13 от него не зависит.", ""]
    parts += ["## 11. Ограничения (§22)", "",
              "- VAL исследовался ранее; вывод репликационный, не подтверждающий.",
              "- Гиперпараметры не переподбирались под K: ответ конфигурационно-специфичен.",
              "- 508 баров дают ограниченную временную мощность; эквивалентность не заявляется.",
              "- Random-уровень обучаемых армов — только 10 наборов и три K.",
              "- Importance модель-специфичен и оценён только на `yetirank`.",
              "- Нативные importance и `n_eff` между семействами численно несопоставимы.",
              "- Отбор сделан один раз; временная устойчивость требует Ш-3.",
              "- Семь атомов `equal_rank x icir-K` посчитаны в З-2 и перенесены в З-3 строкой; "
              "их `scores/` и `influence/` лежат в `z2_primary/` (§20).",
              "- Приёмка З-1 прошла в редакции амендмента А-1: опубликованный якорь "
              "не регенерируется из входов репозитория, поэтому эталоном служит "
              "перегенерированный. Дельты к таблице 3: `equal_rank` −5.84 п.п., "
              "`ic_blend` +2.75 п.п., `lightgbm` −1.15 п.п. См. "
              "`docs/protocol/exp33_amendments.md` и `z1_control/reproduction_check.json`.", ""]
    return "\n".join(parts) + "\n"


def figures() -> list:
    """Плотности случайных наборов по K: видно смещение, а не только интервал.

    Ящик с усами прячет форму — а здесь важна именно она: с падением K
    распределение случайных наборов не столько съезжает, сколько расплывается.
    Поэтому рисуется сглаженная плотность плюс штрихи реальных наблюдений, и
    отдельными метками — детерминированные селекторы.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.stats import gaussian_kde

    m = load_metrics().reset_index()
    eq = m[m["arm"] == "equal_rank"]
    full = eq[eq["rule"] == "full"].iloc[0]
    levels = sorted(fs.K_LEVELS)                      # снизу вверх: 5 -> 260
    panels = [("mean_rankic", "средний дневной RankIC", 1.0, "{:.3f}"),
              ("net_pnl", "net PnL книги B2, %", 100.0, "{:.0f}")]
    sel_style = {"icir": ("#c0392b", "o"), "sharpe": ("#2c7fb8", "s"),
                 "calmar": ("#7a5195", "^")}

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 7.2), sharey=True)
    for ax, (col, label, scale, fmt) in zip(axes, panels):
        for row, k in enumerate(levels):
            vals = eq[(eq["rule"] == "random") & (eq["K"] == k)][col].to_numpy() * scale
            grid = np.linspace(vals.min(), vals.max(), 256)
            dens = gaussian_kde(vals)(grid)
            dens = 0.82 * dens / dens.max()
            ax.fill_between(grid, row, row + dens, color="#4c72b0", alpha=0.32, lw=0)
            ax.plot(grid, row + dens, color="#2f4b7c", lw=1.1)
            ax.plot(vals, np.full_like(vals, row - 0.05), "|", color="#2f4b7c",
                    ms=5, alpha=0.5)
            for rule, (colr, mark) in sel_style.items():
                cell = eq[(eq["rule"] == rule) & (eq["K"] == k)]
                if len(cell) and pd.notna(cell.iloc[0][col]):
                    ax.plot(cell.iloc[0][col] * scale, row + 0.12, mark, color=colr,
                            ms=7, mec="white", mew=0.8, zorder=5)
            ax.text(ax.get_xlim()[0], row + 0.42, f"  n={len(vals)}", fontsize=7.5,
                    color="#666", va="center")
        ax.axvline(full[col] * scale, color="#333", ls="--", lw=1.2, zorder=1)
        ax.text(full[col] * scale, len(levels) - 0.35, " все 347 ", fontsize=8.5,
                color="#333", ha="left")
        ax.set_yticks(range(len(levels)))
        ax.set_yticklabels([f"K={k}" for k in levels])
        ax.set_xlabel(label)
        ax.grid(axis="x", alpha=0.25, lw=0.6)
        ax.set_axisbelow(True)
    handles = [plt.Line2D([], [], color="#4c72b0", lw=6, alpha=0.4,
                          label="плотность случайных наборов")]
    handles += [plt.Line2D([], [], color=c, marker=mk, ls="", ms=7, label=f"{r}-K")
                for r, (c, mk) in sel_style.items()]
    handles += [plt.Line2D([], [], color="#333", ls="--", label="полный набор 347")]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False, fontsize=9)
    fig.suptitle("exp33: что даёт сокращение набора фич\n"
                 "арм equal_rank (П-21), книга B2 top-3/drop-2, VAL 2023-2024",
                 fontsize=12)
    fig.tight_layout(rect=[0, 0.05, 1, 0.94])
    out = fs.OUT / "fig_k_curve_density.png"
    fig.savefig(out, dpi=170)
    plt.close(fig)
    return [out]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="вердикт и отчёт exp33")
    ap.add_argument("--verdict-only", action="store_true",
                    help="посчитать только первичный вердикт §13")
    ap.add_argument("--figures", action="store_true",
                    help="нарисовать плотности случайных наборов по K")
    args = ap.parse_args(argv)
    if args.figures:
        for path in figures():
            print(f"рисунок: {path.relative_to(fs.ROOT)}")
        return 0
    if args.verdict_only:
        print(json.dumps(primary_verdict(), ensure_ascii=False, indent=1, default=float))
        return 0
    fs.write_atomic(fs.OUT / "report.md", build_report())
    print(f"отчёт записан: {(fs.OUT / 'report.md').relative_to(fs.ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
