#!/usr/bin/env python
"""Write a compact report from existing artifacts; does not re-evaluate any period."""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def report(directory: Path) -> Path:
    meta = json.loads((directory / "run_meta.json").read_text())
    s2path = directory / "stage2_report.json"
    s2 = json.loads(s2path.read_text()) if s2path.exists() else {}
    ids = s2.get("admitted") or []
    lines = [f"# Результаты {directory.name}", "",
             f"Оценка: `{meta.get('fitness')}`; пул: `{meta.get('seed_pool')}`; модель: `{meta.get('model')}`.",
             f"Поколений (потолок): {meta.get('epochs')}; кандидатов на поколение: {meta.get('candidates_per_generation')}.",
             f"Панель: `{meta.get('panel_dir')}`; отпечаток: `{meta.get('panel', {}).get('digest', 'не записан')}`.",
             f"Коммит: `{meta.get('repo', {}).get('commit', 'не записан')}`.", "",
             f"Random seed: `{meta.get('random_seed', 'не записан')}`; сетка: `{meta.get('grid', {}).get('resolutions', 'историческая')}`.", "",
             f"Кандидатов на ячейку: {meta.get('cell_archive', {}).get('capacity', 1)}; "
             f"порог |corr|: {meta.get('cell_archive', {}).get('max_abs_corr', 'не применяется')}.", "",
             "## Результат отбора", "",
             (f"Допущено альф: **{len(ids)}**." if s2path.exists() else "Статистический отбор ещё не выполнен."),
             ""]
    if s2path.exists() and not ids:
        lines += ["Ни одна альфа не прошла допуск. Графики лучших кандидатов — исследовательские; итогового портфеля нет.", ""]
    run_status = directory / "run_status.json"
    if run_status.exists():
        status = json.loads(run_status.read_text())
        lines += ["Статус выполнения (0 = успешно): " + ", ".join(f"{k}={v}" for k, v in status.items()) + ".", ""]
    finale_status = directory / "finale/status.json"
    if finale_status.exists():
        status = json.loads(finale_status.read_text())
        if status.get("status") == "ok":
            lines += [f"Сборка портфеля: `{status.get('selection_mode', 'monthly_top')}`; режимы издержек: `{status.get('report_costs', ['net'])}`.", ""]
        if status.get("weighting"):
            lines += [f"Правило весов акций — `{status['weighting']}`.", ""]
        if status.get("observed_oos"):
            lines += ["OOS открыт для наблюдения за портфелем во время исследования.", ""]
        if status.get("status") != "ok":
            lines += ["Итоговый портфель: " + status.get("reason", status["status"]) + ".", ""]
    archive_meta = directory / "exp_meta.json"
    if archive_meta.exists():
        archive = json.loads(archive_meta.read_text())
        lines += [f"В архиве: {archive.get('programs_stored', 0)} программ, валидных {archive.get('valid_factors', 0)}, "
                  f"эволюционных {archive.get('evolved', 0)}.", ""]
    metrics = directory / "finale/metrics.csv"
    if metrics.exists() and ids:
        with metrics.open() as f:
            reader = csv.reader(f)
            rows = list(reader)
        if rows:
            lines += ["## Итоговый лонг-шорт портфель", "",
                      "| " + " | ".join(rows[0]) + " |", "| " + " | ".join("---" for _ in rows[0]) + " |"]
            lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
            lines += ["", "PnL — с дивидендами, без реинвестирования. cost_mode=net: с издержками; gross: без комиссии, спреда и займа; налоговая конвенция дивидендов сохранена.",
                      "Комиссия, спред и ставка займа заданы в finale/strategy.yaml; разложение — cost_attribution.csv. "
                      "Рыночное воздействие не моделируется.", ""]
    lines += ["## Файлы", ""]
    for path in sorted((directory / "plots").glob("fig_growth_compare_*.png")):
        relative = path.relative_to(directory)
        lines.append(f"- B1: [{path.name}]({relative}).")
    for label, path in (("Конфигурация эволюции", "run_config.yaml"), ("Паспорт", "run_meta.json"),
                        ("Сетка и размещение сидов", "grid.json"), ("Версии окружения", "environment.json"),
                        ("Контрольная точка", "checkpoint.json"),
                        ("Конфигурация итогового портфеля", "finale_config.yaml"),
                        ("Архив лучших альф", "SUMMARY.md"), ("Досье отобранных альф", "selected/INDEX.md"),
                        ("График итогового портфеля", "finale/finale.png"),
                        ("Журналы заявок, сделок, позиций и денег", "finale/journals.json"),
                        ("Издержки и сценарий удвоенной комиссии", "finale/cost_attribution.csv"),
                        ("Сравнение со стартовым пулом B1", "plots/initial_pool_comparison.csv"),
                        ("Проверки временной шкалы и накопления B1", "plots/curve_checks.json"),
                        ("Статус построения графиков", "plots/plot_status.json")):
        if (directory / path).exists():
            lines.append(f"- {label}: [{path}]({path}).")
        else:
            lines.append(f"- {label}: пока отсутствует; см. журнал запуска/статус построения.")
    lines += ["", "Код исходного пула: `initial_seeds/`; код валидных альф: `all_elites/<id>/strategy.py`.",
              "Кривые B1 и итогового лонг-шорт портфеля используют разные правила торговли и капитала; сравнивайте внутри одной модели.",
              "Описание терминов и методов: [docs/trading.md](../../docs/trading.md).", ""]
    path = directory / "REPORT.md"
    path.write_text("\n".join(lines))
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--exp", type=int, required=True)
    args = ap.parse_args()
    print(report(ROOT / f"experiments/exp_{args.exp}"))
