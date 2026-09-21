#!/usr/bin/env python
"""Стадия 6 задачи В-1: подготовить новую библиотеку ко входу контура кластеризации.

`clasters_research` читает не факторы, а два артефакта: каталог вайдов `<fid>.parquet`
с их `wides.sha256` и таблицу `factor_stats.csv`. Оба сегодня привязаны к exp_22/exp33
(`clasters_research/config.json`, блок `inputs`), поэтому новая библиотека без этой
подготовки в решётку не попадает.

Ключевой выбор здесь один и он вынесен наружу: **на каких барах считать статистику**,
от которой зависят знаки, представители кластера и матрица сходства.

    --stats-span visible  (по умолчанию) — только бары, которые видела эволюция.
                          Кластеризация дыр не видит, и право на вывод по дырам
                          не расходуется ещё раз;
    --stats-span holes    — только бары дыр. Статистика вневыборочная, но те же бары
                          уже прочитаны стадией 2 и комбайнерами;
    --stats-span full     — вся панель. Самое простое и самое грязное.

Книжные величины (`sharpe_b2`, `calmar_b2`) по умолчанию НЕ считаются: одиночная книга
на фактор стоит порядка секунд, на библиотеке в сотни факторов это часы, а геометрия
кластеров строится по RankIC. Включаются ключом `--book-metrics`.

TEST не открывается: панель train_val.

    PYTHONPATH=src .venv/bin/python scripts/cutout_cluster_prep.py --exp 40
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))


def main() -> int:
    ap = argparse.ArgumentParser(description="вход кластеризации для новой библиотеки (В-1.7)")
    ap.add_argument("--exp", type=int, required=True)
    ap.add_argument("--factors", default=None,
                    help="каталог библиотеки (дефолт experiments/exp_<N>/selected_strong)")
    ap.add_argument("--manifest", default=None, help="манифест розыгрыша окон")
    ap.add_argument("--fit-exclude", default=None, help="строка окон вместо манифеста")
    ap.add_argument("--stats-span", choices=("visible", "holes", "full"), default="visible",
                    help="бары, на которых считается статистика и матрица сходства")
    ap.add_argument("--book-metrics", action="store_true",
                    help="считать sharpe_b2/calmar_b2 по одиночной книге на фактор")
    ap.add_argument("--top-k", type=int, default=3)
    ap.add_argument("--n-drop", type=int, default=2)
    ap.add_argument("--out", default=None,
                    help="дефолт experiments/exp_<N>/cluster_input")
    args = ap.parse_args()

    exp_dir = ROOT / "experiments" / f"exp_{args.exp}"
    factors_dir = Path(args.factors) if args.factors else exp_dir / "selected_strong"
    if not factors_dir.is_absolute():
        factors_dir = ROOT / factors_dir
    out_dir = Path(args.out) if args.out else exp_dir / "cluster_input"
    wides_dir = out_dir / "wides"
    wides_dir.mkdir(parents=True, exist_ok=True)

    meta_path = exp_dir / "run_meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    for key, val in (meta.get("constants") or {}).items():
        if key.startswith("ALPHA_"):
            os.environ.setdefault(key, str(val))
    if meta.get("panel_dir"):
        os.environ.setdefault("ALPHA_PANEL_DIR", str(meta["panel_dir"]))
    contract = meta.get("contract_dir")
    if contract and not Path(contract).is_dir():
        fallback = ROOT / "src" / "alpha_factors_run" / f"exp{args.exp}"
        contract = str(fallback) if fallback.is_dir() else None
    if contract:
        sys.path.insert(0, contract)

    from factor_research.ic_metrics import ic_series, icir
    from foundation.eval_protocol import EVAL_PROTOCOL
    from foundation.market_series import ic_target
    from foundation.panel_loader import load_panel
    from foundation.splits import in_windows, parse_exclude_windows
    import run_stage3 as s3

    # окна выреза: манифест, строка или паспорт
    if args.manifest:
        spec = json.loads(Path(args.manifest).read_text())["alpha_fit_exclude"]
    elif args.fit_exclude:
        spec = args.fit_exclude
    else:
        spec = ((meta.get("fit_exclude") or {}).get("spec") or "")
    windows = parse_exclude_windows(spec)
    if not windows and args.stats_span != "full":
        raise SystemExit(f"--stats-span {args.stats_span} требует окон выреза; "
                         "задайте --manifest/--fit-exclude или используйте full")

    fids = [d.name for d in sorted(factors_dir.iterdir())
            if d.is_dir() and (d / "factor.py").is_file()]
    if not fids:
        raise SystemExit(f"в {factors_dir} нет подкаталогов с factor.py")

    panel = load_panel("train_val", include_warmup=True)
    ret = panel["ret"].unstack("secid")
    dates = ret.index
    skip = EVAL_PROTOCOL.ic_skip_bars + EVAL_PROTOCOL.horizon_bars
    fwd = ic_target(ret, panel, beta_window_bars=EVAL_PROTOCOL.beta_window_bars).shift(-skip)

    hole_mask = in_windows(dates, windows) if windows else np.zeros(len(dates), bool)
    if args.stats_span == "visible":
        span = dates[~hole_mask]
    elif args.stats_span == "holes":
        span = dates[hole_mask]
    else:
        span = dates
    fwd_span = fwd.loc[span]
    if args.stats_span == "holes":
        # Ведомость просмотров блоков (п.16): кластеризация читает бары дыр третий раз.
        from foundation.block_geometry import record_block_view
        record_block_view(exp_dir, consumer="cutout_cluster_prep", purpose="cluster_stats",
                          n_blocks=len(windows), n_bars=int(hole_mask.sum()))
    print(f"библиотека {len(fids)} факторов из {factors_dir.relative_to(ROOT)}")
    print(f"статистика на баре span={args.stats_span}: {len(span)} баров "
          f"{span[0].date()}..{span[-1].date()}")

    checksums: dict[str, str] = {}
    rows: list[dict] = []
    for i, fid in enumerate(fids, 1):
        path = wides_dir / f"{fid}.parquet"
        if path.is_file():
            wide = pd.read_parquet(path)
            wide.index = pd.DatetimeIndex(wide.index)
        else:
            wide = s3._factor_wide((factors_dir / fid / "factor.py").read_text(), panel)
            wide.index.name, wide.columns.name = "begin", "secid"
            wide.to_parquet(path)
        checksums[fid] = hashlib.sha256(path.read_bytes()).hexdigest()

        f_span = wide.reindex(index=span, columns=fwd_span.columns)
        ics = ic_series(f_span, fwd_span, method="spearman")
        mean_ic = float(ics.mean())
        sd_ic = float(ics.std(ddof=1)) if len(ics) > 1 else float("nan")
        v = float(icir(f_span, fwd_span, method="spearman"))
        source = "icir"
        if v != v:
            v, source = mean_ic, "mean_ic"
        if v != v:
            source = "default"
        sign = 1.0 if (v != v or v >= 0) else -1.0
        cover = float(f_span.notna().to_numpy().mean())
        row = {"fid": fid, "mean_rankic": mean_ic, "abs_mean_rankic": abs(mean_ic),
               "sd_rankic": sd_ic, "icir": v, "abs_icir": abs(v) if v == v else float("nan"),
               "sign_fit": sign, "sign_source": source,
               "n_bars": int(len(span)), "coverage": cover,
               "sharpe_b2": float("nan"), "calmar_b2": float("nan")}

        if args.book_metrics:
            from factor_portfolio.beta_neutral import simulate_beta_neutral
            from foundation.scoring import calmar_from_path

            res = simulate_beta_neutral(wide * sign, panel, sim_start=span[0],
                                        sim_stop=span[-1], top_k=args.top_k,
                                        n_drop=args.n_drop)
            net = res.net.reindex(span).fillna(0.0)
            eq = (1.0 + net).cumprod().to_numpy()
            row["sharpe_b2"] = float(res.metrics.get("sharpe", float("nan")))
            row["calmar_b2"] = float(calmar_from_path(eq)) if eq.size else float("nan")
        rows.append(row)
        if i % 25 == 0 or i == len(fids):
            print(f"  {i}/{len(fids)}", flush=True)

    stats = pd.DataFrame(rows)[
        ["fid", "mean_rankic", "abs_mean_rankic", "sd_rankic", "icir", "abs_icir",
         "sign_fit", "sign_source", "sharpe_b2", "calmar_b2", "n_bars", "coverage"]]
    stats.to_csv(out_dir / "factor_stats.csv", index=False)
    (out_dir / "wides.sha256").write_text(json.dumps(checksums, ensure_ascii=False, indent=1))

    manifest = {
        "exp": args.exp,
        "library": str(factors_dir.relative_to(ROOT)),
        "n_factors": len(fids),
        "stats_span": args.stats_span,
        "span_bars": int(len(span)),
        "span_range": [str(span[0].date()), str(span[-1].date())],
        "book_metrics": bool(args.book_metrics),
        "fit_exclude": spec,
        "n_windows": len(windows),
        "protocol": EVAL_PROTOCOL.fingerprint(),
        # То, что нужно подменить в clasters_research/config.json, чтобы решётка
        # считалась по этой библиотеке, а не по exp_22/exp33.
        "clasters_config_overrides": {
            "inputs.strong_universe_dir": str(factors_dir.relative_to(ROOT)),
            "inputs.wides_dir": str(wides_dir.relative_to(ROOT)),
            "inputs.wides_checksums": str((out_dir / "wides.sha256").relative_to(ROOT)),
            "inputs.factor_stats": str((out_dir / "factor_stats.csv").relative_to(ROOT)),
            "inputs.expected_n_factors": len(fids),
            "inputs.expected_n_strong": len(fids),
            "axes.k_identity": len(fids),
        },
    }
    (out_dir / "prep_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f"готово: {out_dir}")
    print("подставьте в clasters_research/config.json значения из "
          f"{(out_dir / 'prep_manifest.json').relative_to(ROOT)}:clasters_config_overrides "
          f"(в том числе axes.k_identity = {len(fids)} — baseline К-13 на этой библиотеке)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
