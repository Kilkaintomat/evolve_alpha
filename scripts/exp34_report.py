#!/usr/bin/env python
"""exp34: сборка report.md из артефактов стадий. Ничего не считает заново.

Отчёт обязан говорить две вещи прямым текстом, иначе он вводит в заблуждение: работа
черновая (ответы на вопросы постановки не получены, значения выбраны исполнителем) и
VAL просмотрен трижды, поэтому вывод репликационный.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/exp34_report.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exp33_feature_sets as fs33
import exp34_selectors as sel
import exp34_run as run


def _table(frame: pd.DataFrame, fmt: str = "{:.6f}") -> str:
    head = "| " + " | ".join(map(str, frame.columns)) + " |"
    rule = "|" + "|".join("---" for _ in frame.columns) + "|"
    lines = [head, rule]
    for _, row in frame.iterrows():
        cells = ["—" if isinstance(v, float) and pd.isna(v)
                 else fmt.format(v) if isinstance(v, float) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _pos_table(rows: list[dict]) -> str:
    frame = pd.DataFrame(rows)[["set_id", "T", "p_plus", "p_minus",
                                "mean_d", "ci95_low", "ci95_high"]]
    return _table(frame)


def _fit_reading(struct: pd.DataFrame) -> list[str]:
    """Что уже видно на FIT, без единого числа с VAL."""
    row = {r["rule"]: r for _, r in struct[struct["K"] == sel.PRIMARY_K].iterrows()}
    line = ", ".join(
        f"`{r}` — eff rank {row[r]['effective_rank']:.1f}, FIT RankIC "
        f"{row[r]['fit_mean_rankic']:.4f}"
        for r in ("greedy_concentrate", "greedy_decorr", "forward_ic", "cluster_rep")
        if r in row)
    return [
        "## 5.1. Что уже видно на FIT", "",
        "Ни одного числа с VAL здесь нет; всё измерено на 2245 барах FIT.", "",
        f"При K=30: {line}; средний случайный набор — eff rank "
        f"{row['cluster_rep']['random_eff_rank_mean']:.1f}, FIT RankIC "
        f"{row['cluster_rep']['random_fit_rankic_mean']:.4f}.", "",
        "Отсюда два наблюдения.", "",
        "**Effective rank сам по себе FIT-доходность не объясняет.** Разброс структуры "
        "между `greedy_concentrate` и `cluster_rep` десятикратный, а FIT RankIC у обоих "
        "лежит в 0.0422…0.0429, то есть на уровне случайного набора. Композит `equal_rank` "
        "почти безразличен к тому, насколько разнесены его входы.", "",
        "**Разницу делает критерий качества, а не разнообразие.** Оба селектора, которые "
        "смотрят на `abs_icir` или прямо на IC композита, поднимают FIT RankIC до "
        "0.047…0.059 — и делают это как при eff rank 4.3, так и при 16.5.", "",
        "Это согласуется с H-доминанта и, если подтвердится на VAL, объясняет нулевой "
        "результат exp33 лучше, чем H-структ. Но это FIT: `forward_ic` FIT-цель и "
        "оптимизирует, его 0.0590 — подгонка по построению, и перенос ею не доказан.", ""]


def build() -> str:
    manifest = json.loads(sel.SETS.read_text())
    parity = json.loads((run.OUT / "parity_check.json").read_text())
    gate = json.loads((run.STAGE_A / "gate.json").read_text())
    struct = pd.read_csv(run.STAGE_A / "set_structure.csv")
    struct33 = pd.read_csv(fs33.STAGE_DIR["z0"] / "set_structure.csv")
    random33 = struct33[struct33["rule"] == "random"]

    parts = ["# exp34 — отбор фич на разнообразие: результаты", ""]

    parts += [
        "## 0. Статус", "",
        "**Это черновой прогон, а не предзарегистрированный эксперимент.** Ответы на "
        "четырнадцать вопросов постановки не получены; все значения помечены «(Р)» в "
        "`docs/protocol/exp34_diversity_selection.md` и выбраны исполнителем. Правило "
        "решения записано в протокол ДО расчёта стадии B, но если после правок автора "
        "изменится первичный селектор, порог θ или критерий качества, честной "
        "формулировкой станет «повторный прогон после просмотра VAL».",
        "",
        "VAL 2023–2024 к этому моменту просмотрен трижды: в работах, мотивировавших "
        "exp33; в самом exp33; и здесь. Вывод репликационный, а не подтверждающий.", ""]

    parts += [
        "## 1. Входы и отпечатки", "",
        f"- панель `{parity['fp']['panel']}`, библиотека `{parity['fp']['library']}`",
        f"- наборы exp34 `{(parity['fp']['sets_sha256'] or '')[:16]}`, "
        f"наборы exp33 `{(parity['fp']['exp33_primary_sets_sha256'] or '')[:16]}`, "
        f"вайды exp33 `{parity['fp']['exp33_wides_sha256'][:16]}`",
        f"- `{parity['fp']['eval_protocol']}`",
        f"- критерий качества `{manifest['quality_criterion']}`, "
        f"корреляция: {manifest['corr_basis']}",
        f"- наборов: {len(manifest['sets'])} = 4 селектора x 7 уровней K", ""]

    esc = manifest["selectors"]["greedy_decorr"].get("theta_escalations", [])
    parts += [
        "## 2. Что сделали селекторы", "",
        f"- `greedy_decorr`: порог θ0 = {manifest['selectors']['greedy_decorr']['theta0']}, "
        f"эскалаций θ на пути до K=260: **{len(esc)}**"
        + (f" (шаги {', '.join(str(e['step']) for e in esc[:8])}"
           + (", …" if len(esc) > 8 else "") + ")" if esc else ""),
        f"- `cluster_rep`: кластеров получено "
        f"{manifest['selectors']['cluster_rep']['n_clusters']} — добора не потребовалось "
        f"нигде" if all(int(v) == int(k) for k, v in
                        manifest["selectors"]["cluster_rep"]["n_clusters"].items())
        else f"- `cluster_rep`: кластеров получено "
             f"{manifest['selectors']['cluster_rep']['n_clusters']}",
        "- `forward_ic` и `greedy_concentrate`: пути вложены по построению, наборы всех K "
        "— префиксы одной последовательности", ""]

    parts += [
        "## 3. П-0: гейт паритета", "",
        f"Итог: **{'пройден' if parity['passed'] else 'ПРОВАЛЕН'}**.", "",
        f"- атом `equal_rank x icir_K30` против опубликованного ряда exp33: "
        f"max_abs_delta `{parity['checks']['atom_vs_exp33']['max_abs_delta']:.3g}` "
        f"на {parity['checks']['atom_vs_exp33']['n_bars']} барах",
        f"- векторизованный RankIC против `exp_stats.daily_rankic` на одном композите: "
        f"max_abs_delta `{parity['checks']['fast_rankic']['max_abs_delta_same_composite']:.3g}`; "
        f"сдвиг среднего от другого порядка накопления в поиске "
        f"`{parity['checks']['fast_rankic']['mean_shift_search_composite']:+.3g}` "
        f"({parity['checks']['fast_rankic']['bars_flipped_by_tie']} баров с перевёрнутой ничьёй)",
        f"- матрица корреляций против `set_structure.csv` на всех "
        f"{parity['checks']['corr_vs_exp33']['n_sets']} наборах exp33: max_abs_delta "
        f"`{parity['checks']['corr_vs_exp33']['max_abs_delta']:.3g}`", ""]

    # --- стадия A ---------------------------------------------------------------------
    ref_rows = []
    for k in sel.K_LEVELS:
        null = random33[random33["K"] == k]
        ref_rows.append({"K": str(k), "n_random": len(null),
                         "eff_rank_mean": float(null["effective_rank"].mean()),
                         "eff_rank_p95": float(null["effective_rank"].quantile(0.95)),
                         "eff_rank_max": float(null["effective_rank"].max()),
                         "mean_abs_corr": float(null["mean_abs_corr"].mean())})
    show = struct[["set_id", "K", "effective_rank", "random_eff_rank_mean",
                   "p_plus_eff_rank", "mean_abs_corr", "p90_abs_corr"]].copy()
    show["K"] = show["K"].astype(int).astype(str)
    fit = struct[["set_id", "K", "fit_mean_rankic", "random_fit_rankic_mean",
                  "p_plus_fit_rankic"]].copy()
    fit["K"] = fit["K"].astype(int).astype(str)

    parts += [
        "## 4. Стадия A: структура наборов на FIT", "",
        "Случайный уровень взят из `z0_preflight/set_structure.csv` exp33 — это тот же "
        "нуль, что и в §2 протокола.", "",
        _table(pd.DataFrame(ref_rows)), "",
        "Наборы селекторов; `p_plus_eff_rank` — доля случайных наборов с effective rank "
        "не ниже, чем у селектора:", "",
        _table(show), "",
        f"**Гейт (§С-A): {'ПРОЙДЕН' if gate['passed'] else 'НЕ ПРОЙДЕН'}.** "
        f"`{gate['selector']}` при K={gate['K']}: effective rank "
        f"{gate['effective_rank']:.3f} против среднего по {gate['n_random']} случайным "
        f"наборам {gate['random_mean']:.3f} (p95 {gate['random_p95']:.3f}); "
        f"`p_plus` = {gate['p_plus_eff_rank']:.3f} при пороге {gate['alpha']}.", "",
        "### Диагностика на FIT (в гейт не входит)", "",
        "Средний дневной RankIC композита `equal_rank` на 2245 барах FIT и доля случайных "
        "наборов того же K, которые не хуже. Нужна, чтобы разрыв «подгонка на FIT против "
        "переноса на VAL» был виден числом.", "",
        _table(fit), ""]

    scan_path = run.STAGE_A / "theta_scan.csv"
    if scan_path.is_file():
        scan = pd.read_csv(scan_path)[["theta", "effective_rank", "mean_abs_corr",
                                       "p_plus_eff_rank", "n_escalations",
                                       "fit_mean_rankic"]]
        parts += [
            "### Чувствительность `greedy_decorr` к θ (FIT, гейтом не является)", "",
            "θ выбирается по структуре на FIT и фиксируется ДО стадии B. Выбирать θ по "
            "результату на VAL нельзя — это ровно та степень свободы, которой работа "
            "избегает.", "",
            _table(scan, "{:.4f}"), ""]

    # --- стадия B ---------------------------------------------------------------------
    best = struct.loc[struct[struct["K"] == sel.PRIMARY_K]["effective_rank"].idxmax()]
    verdict_path = run.STAGE_B / "verdict.json"
    if not gate["passed"] or not verdict_path.is_file():
        parts += [
            "## 5. Стадия B", "",
            "**Не запускалась.** Гейт стадии A не пройден на ОБЪЯВЛЕННОМ первичном "
            "селекторе, поэтому VAL по наборам exp34 не просматривался.", "",
            "Читать это надо точно. Провалилось не «разнообразие недостижимо»: при K=30 "
            f"`{best['set_id']}` даёт effective rank {best['effective_rank']:.2f} против "
            f"случайного среднего {best['random_eff_rank_mean']:.2f}, то есть разнообразный "
            "набор из этой библиотеки собирается легко. Провалился конкретный селектор: "
            f"`{gate['selector']}` с θ = 0.70 даёт "
            f"{gate['effective_rank']:.2f} — МЕНЬШЕ случайного. Причина видна в θ-скане: "
            "у полной библиотеки p90 всех парных |corr| равен 0.526, поэтому порог 0.70 "
            "почти ничего не отсекает, и жадный просто набирает верхушку ICIR, которая "
            "сама по себе скоррелирована на 0.58 (exp33, §2 протокола).", "",
            "**Следствие, и оно ценное:** VAL по наборам exp34 не тронут ни разу. Если "
            "после правок постановки первичным станет селектор, который гейт проходит, "
            "стадию B ещё можно провести как настоящую предрегистрацию, а не как "
            "«повторный прогон после просмотра VAL».", ""]
        parts += _fit_reading(struct)
    else:
        verdict = json.loads(verdict_path.read_text())
        metrics = pd.read_csv(run.STAGE_B / "metrics.csv")
        parts += [
            "## 5. Стадия B: первичный вердикт (§8)", "",
            f"**{verdict['outcome']}**", "",
            f"- `T({verdict['primary']['set_id']})` = {verdict['primary']['T']:.6f}, "
            f"среднее по {verdict['n_random']} random-30 = {verdict['T_random_mean']:.6f}, "
            f"95-й перцентиль = {verdict['T_random_p95']:.6f}",
            f"- `p_plus` = {verdict['primary']['p_plus']:.3f}, "
            f"`p_minus` = {verdict['primary']['p_minus']:.3f} "
            f"(шаг {verdict['p_step']:.3f})",
            f"- `mean(d_t)` = {verdict['primary']['mean_d']:+.6f}, 95% CI "
            f"[{verdict['primary']['ci95_low']:+.6f}, {verdict['primary']['ci95_high']:+.6f}] "
            f"(блок {verdict['bootstrap']['block']}, {verdict['bootstrap']['n_boot']} "
            f"ресэмплов, сид {verdict['bootstrap']['seed']}, "
            f"{verdict['bootstrap']['n_days']} баров)", "",
            "Эквивалентность не заявляется: на 508 барах практическую эквивалентность "
            "малого эффекта надёжно установить нельзя.", "",
            "### Описательные позиции остальных селекторов при K=30", "",
            "Исходом НЕ являются (§9): первичный селектор один, остальные три — "
            "иллюстрации, поправка на множественность не применяется, потому что "
            "множественного тестирования нет.", "",
            _pos_table([verdict["primary"]] + verdict["descriptive_K30"]), "",
            "### Кривые по K", "",
            "Средний дневной RankIC на VAL; колонка `random` — среднее по наборам своего "
            "K из exp33.", ""]
        curve = metrics.pivot_table(index="K", columns="rule", values="mean_rankic")
        rnd = (pd.read_csv(fs33.STAGE_DIR["z2"] / "metrics.csv")
               .query("rule == 'random'").groupby("K")["mean_rankic"].mean())
        curve["random"] = rnd
        curve = curve.sort_index(ascending=False).reset_index()
        curve["K"] = curve["K"].astype(int).astype(str)
        parts += [_table(curve), ""]

    parts += [
        "## 6. Ограничения", "",
        "- Черновик: значения «(Р)» выбраны исполнителем, ответов автора нет.",
        "- VAL просмотрен трижды; вывод репликационный, не подтверждающий.",
        "- Инференция только при K=30; остальные шесть уровней описательные "
        "(30 случайных сидов, шаг p = 0.032).",
        "- θ = 0.70 взят из прода и на этой библиотеке почти не связывает; "
        "чувствительность измерена и приложена, но θ для стадии B ещё не выбран.",
        "- Первичный селектор черновика гейт не прошёл; выбор первичного селектора "
        "открыт и должен быть сделан до стадии B.",
        "- Отбор сделан один раз на всём FIT; временная устойчивость требует Ш-3.",
        "- Боевой комбайнер не меняется ни при каком исходе (П-21).", ""]

    text = "\n".join(parts)
    fs33.write_atomic(run.OUT / "report.md", text)
    print(f"report.md: {len(text.splitlines())} строк")
    return text


if __name__ == "__main__":
    build()
