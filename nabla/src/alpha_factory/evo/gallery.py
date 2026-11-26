"""Published chart assets for a single run, including manifest provenance."""

from pathlib import Path

from .common import within

CAPTIONS = {
    "equity_train": "Капитал и просадка · IS",
    "equity_val": "Капитал и просадка · VAL",
    "equity_oos": "Капитал и просадка · OOS",
    "equity_val_oos": "Капитал и просадка · VAL и OOS",
    "equity_train_val": "Капитал и просадка · IS и VAL",
    "equity_train_val_oos": "Капитал и просадка · IS, VAL и OOS",
    "evo_children": "Результаты потомков и ход эволюции",
    "metrics_children": "Метрики кандидатов",
    "metrics_by_epoch": "Метрики по эпохам",
    "objective_by_epoch": "Целевая функция по эпохам",
    "finale": "Сравнение портфелей прогона",
    "equity": "Капитал или накопленный P&L по данным оценщика",
    "admission_blocks": "Результаты по квартальным блокам допуска",
    "quality_curve": "Rank IC и Sharpe наблюдателя на обучении и валидации",
    "continuous_equity": "Непрерывный портфель с реинвестированием и просадка",
    "performance": "Стоимость портфеля и просадка",
}


def discover(arc):
    found = {}
    manifest = arc.json("plots/manifest.json", {})
    defs = manifest.get("figures", {})
    for key, desc in defs.items() if isinstance(defs, dict) else ():
        for item in desc.get("files", []):
            path = Path("plots") / item["path"]
            if path.suffix.lower() == ".png":
                within(arc.root, path)
                found[path.as_posix()] = (
                    desc.get("title") or CAPTIONS.get(key, key),
                    item.get("sha256"),
                )
    for pattern in (
        "*.png",
        "plots/**/*.png",
        "figures/**/*.png",
        "finale/**/*.png",
        "robust/admission_blocks.png",
        "robust/continuous_equity.png",
        "monitor/quality_curve.png",
        "top_pnl/**/*.png",
        "champion*/**/*.png",
        "top3*/**/*.png",
    ):
        for path in sorted(arc.root.glob(pattern)):
            name = path.relative_to(arc.root).as_posix()
            found.setdefault(
                name, (CAPTIONS.get(path.stem, path.stem.replace("_", " ")), None)
            )
    checks = (
        arc.json("manifest.json", {}).get("artifacts", {})
        if (arc.root / "performance.json").exists()
        or (arc.root / "summary.json").exists()
        else {}
    )
    return [
        dict(
            path=name,
            source_path=name,
            caption=f"{caption} · {name}",
            sha256=digest or (checks.get(name) if isinstance(checks, dict) else None),
        )
        for name, (caption, digest) in found.items()
    ]
