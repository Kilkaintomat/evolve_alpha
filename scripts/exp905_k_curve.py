#!/usr/bin/env python
"""exp_905: кривая книги по размеру набора на вырезанных окнах.

Для каждого набора из `selectors/feature_sets.json` собирается каталог-подмножество
(симлинки на selected_ensemble/<fid>) и прогоняется `cutout_wf_rankers.py` в схеме
`holes`. Ряды факторов берутся из общего кэша, поэтому пересчёта факторов нет.

Книга — B2 бета-нейтральная, три имени на ногу, две замены за бар, 3 бп за сторону:
боевая конвенция кампании.

Окно 2023-2024 не открывается: схема holes считает только по вырезанным окнам.

Запуск:
    PYTHONPATH=src .venv/bin/python scripts/exp905_k_curve.py --rules cluster_rep
    PYTHONPATH=src .venv/bin/python scripts/exp905_k_curve.py --rules cluster_rep forward_ic --k 8 16 32
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXP = ROOT / "experiments" / "exp_905"
SETS = EXP / "selectors" / "feature_sets.json"
LIB = EXP / "selected_ensemble"
CACHE = EXP / "cutout_wf" / "wides"
WORK = EXP / "selectors" / "k_curve"
ARMS = "equal_rank,ic_blend"

# Девять окон строго левее замка кампании. Паспорт exp_905 хранит ОДИННАДЦАТЬ окон,
# включая 2023-07-24 и 2024-07-22 — они внутри окна кампании 2023-2024 и в исследовательский
# цикл не берутся НИКОГДА. Раннер по умолчанию читает спеку из паспорта целиком, поэтому
# окна задаются здесь явно, а не наследуются.
HOLES_9 = ",".join((
    "2014-02-24:2014-05-04", "2015-05-25:2015-08-02", "2016-10-03:2016-12-11",
    "2017-07-17:2017-09-24", "2018-07-16:2018-09-23", "2019-10-21:2019-12-29",
    "2020-04-13:2020-06-21", "2021-07-26:2021-10-03", "2022-07-18:2022-09-25",
))


def subset_dir(set_id: str, fids: list[str]) -> Path:
    """Каталог-подмножество из симлинков; пересобирается при каждом запуске."""
    d = WORK / "subsets" / set_id
    if d.exists():
        for child in d.iterdir():
            if child.is_symlink() or child.is_dir():
                child.unlink() if child.is_symlink() else None
    d.mkdir(parents=True, exist_ok=True)
    for fid in fids:
        src = LIB / fid
        if not (src / "factor.py").is_file():
            raise SystemExit(f"нет factor.py у {fid} в {LIB}")
        link = d / fid
        if not link.exists():
            link.symlink_to(src, target_is_directory=True)
    return d


CAMPAIGN_WINDOW = "2023-01-01:2024-12-31"


def run_one(set_id: str, fids: list[str], *, arms: str, dry: bool,
            campaign_test: bool = False) -> dict | None:
    src = subset_dir(set_id, fids)
    out = WORK / ("runs_ctest" if campaign_test else "runs") / set_id
    cmd = [sys.executable, "scripts/cutout_wf_rankers.py",
           "--exp", "905", "--scheme", "holes",
           "--factors", str(src.relative_to(ROOT)),
           "--cache", str(CACHE.relative_to(ROOT)),
           "--out", str(out.relative_to(ROOT)),
           "--fit-exclude", HOLES_9,
           "--arms", arms]
    if campaign_test:
        cmd.append("--campaign-test")
    if dry:
        print("  " + " ".join(cmd))
        return None
    t0 = time.time()
    env = {**__import__("os").environ, "PYTHONPATH": "src"}
    if campaign_test:
        env["ALPHA_CAMPAIGN_TEST"] = CAMPAIGN_WINDOW
        env["ALPHA_CAMPAIGN_TEST_OK"] = "1"
    res = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    dt = time.time() - t0
    if res.returncode != 0:
        tail = "\n".join((res.stderr or res.stdout).strip().splitlines()[-4:])
        print(f"  {set_id}: ОШИБКА за {dt:.0f} с\n{tail}", flush=True)
        return None
    mpath = out / "metrics.json"
    if not mpath.is_file():
        print(f"  {set_id}: прогон прошёл, но metrics.json нет", flush=True)
        return None
    print(f"  {set_id}: готово за {dt:.0f} с", flush=True)
    return json.loads(mpath.read_text())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="кривая книги по размеру набора")
    ap.add_argument("--rules", nargs="+", default=["cluster_rep"])
    ap.add_argument("--k", type=int, nargs="+", default=None)
    ap.add_argument("--arms", default=ARMS)
    ap.add_argument("--campaign-test", action="store_true",
                    help="дополнительно оценить каждый набор на окне кампании 2023-2024")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    if not SETS.is_file():
        raise SystemExit(f"нет {SETS.relative_to(ROOT)} — сначала scripts/exp905_selectors.py")
    sets = json.loads(SETS.read_text())["sets"]
    want = [s for s in sets if s["rule"] in args.rules
            and (args.k is None or s["K"] in args.k)]
    if not want:
        raise SystemExit("под фильтры не попал ни один набор")

    WORK.mkdir(parents=True, exist_ok=True)
    print(f"наборов к прогону: {len(want)}, руки {args.arms}", flush=True)

    collected = {}
    for s in sorted(want, key=lambda x: (x["rule"], x["K"])):
        m = run_one(s["set_id"], s["fids"], arms=args.arms, dry=args.dry_run,
                    campaign_test=args.campaign_test)
        if m is not None:
            collected[s["set_id"]] = {"rule": s["rule"], "K": s["K"], "metrics": m}

    if args.dry_run:
        return 0

    name = "collected_ctest.json" if args.campaign_test else "collected.json"
    (WORK / name).write_text(
        json.dumps(collected, ensure_ascii=False, indent=1, default=float))
    print(f"\nwrote {(WORK / name).relative_to(ROOT)} "
          f"({len(collected)} из {len(want)})")
    return 0 if len(collected) == len(want) else 1


if __name__ == "__main__":
    raise SystemExit(main())
