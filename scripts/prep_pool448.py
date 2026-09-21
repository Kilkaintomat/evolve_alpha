#!/usr/bin/env python
"""Подготовить исходный пул 448 факторов к прогонам: каталог и кэш рядов.

Пул лежит плоским списком файлов в src/seed_pools/alpha_448. Раннеры ждут каталог
вида <id>/factor.py, а ряды берут из кэша по имени <id>.parquet. Скрипт делает и то
и другое. Идемпотентен: посчитанные ряды не пересчитываются.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/prep_pool448.py
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POOL = ROOT / "src" / "seed_pools" / "alpha_448"
OUT = ROOT / "experiments" / "pool_448"
FACTORS = OUT / "factors"
WIDES = OUT / "wides"
PASSPORT = ROOT / "experiments" / "exp_22" / "run_meta.json"


def bootstrap() -> None:
    """Константы контура из паспорта exp_22: они читаются на импорте foundation."""
    meta = json.loads(PASSPORT.read_text())
    for k, v in (meta.get("constants") or {}).items():
        if k.startswith("ALPHA_"):
            os.environ.setdefault(k, str(v))
    os.environ.pop("ALPHA_PARTITION", None)
    contract = ROOT / "src" / "alpha_factors_run" / "exp22"
    if contract.is_dir():
        sys.path.insert(0, str(contract))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="каталог и кэш рядов для пула 448")
    ap.add_argument("--limit", type=int, default=None, help="считать только первые N")
    ap.add_argument("--partition", default="train_val",
                    choices=["train_val", "train_val_test"],
                    help="train_val_test открывает холдаут 2025+ и требует санкции")
    ap.add_argument("--wides", default=None,
                    help="каталог кэша рядов; по умолчанию experiments/pool_448/wides")
    args = ap.parse_args(argv)

    bootstrap()
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_stage3 as s3
    from foundation.panel_loader import load_panel

    wides_dir = Path(args.wides) if args.wides else WIDES
    if not wides_dir.is_absolute():
        wides_dir = ROOT / wides_dir
    if args.partition == "train_val_test":
        # Кэш на полной панели пишется ОТДЕЛЬНО: ряды train_val остаются нетронутыми,
        # иначе посчитанные на них числа перестают воспроизводиться.
        os.environ["ALPHA_PARTITION"] = "test"
        os.environ["ALPHA_HOLDOUT_OK"] = "1"
        if wides_dir == WIDES:
            raise SystemExit("для полной панели укажите отдельный --wides")
        print("ВНИМАНИЕ: ряды считаются на панели с холдаутом 2025+", flush=True)

    seeds = sorted(POOL.glob("seed_*.py"))
    if args.limit:
        seeds = seeds[:args.limit]
    FACTORS.mkdir(parents=True, exist_ok=True)
    wides_dir.mkdir(parents=True, exist_ok=True)

    panel = load_panel(args.partition)
    built = cached = failed = 0
    errors = []
    t0 = time.time()
    for i, src in enumerate(seeds, 1):
        fid = src.stem
        d = FACTORS / fid
        d.mkdir(exist_ok=True)
        code = src.read_text()
        target = d / "factor.py"
        if not target.exists() or target.read_text() != code:
            target.write_text(code)
        w_path = wides_dir / f"{fid}.parquet"
        if w_path.is_file():
            cached += 1
        else:
            try:
                wide = s3._factor_wide(code, panel)
                wide.to_parquet(w_path)
                built += 1
            except Exception as exc:
                failed += 1
                errors.append({"fid": fid, "error": f"{type(exc).__name__}: {exc}"[:200]})
        if i % 100 == 0 or i == len(seeds):
            print(f"  {i}/{len(seeds)}  посчитано {built}, из кэша {cached}, "
                  f"ошибок {failed}", flush=True)

    (OUT / f"prep_report_{wides_dir.name}.json").write_text(json.dumps(
        {"pool": str(POOL.relative_to(ROOT)), "partition": args.partition,
         "wides": str(wides_dir.relative_to(ROOT)), "n_seeds": len(seeds),
         "built": built, "cached": cached, "failed": failed,
         "seconds": round(time.time() - t0, 1), "errors": errors},
        ensure_ascii=False, indent=1))
    print(f"\nготово за {time.time()-t0:.0f}с: рядов {built + cached} из {len(seeds)}, "
          f"ошибок {failed}")
    if errors:
        print("первые ошибки:")
        for e in errors[:5]:
            print(f"  {e['fid']}: {e['error'][:90]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
