"""Run the ordinary Stage 2 on the TRAIN elites of a finished local evolution."""
import json
import os
from pathlib import Path
import re

import pandas as pd
import yaml

from refresh_plots import ROOT
from run_config import apply_environment


def prepare(run, dest, demo_fallback):
    state = json.loads((run / "state.json").read_bytes())
    summary = json.loads((run / "summary.json").read_bytes())
    settings = state["settings"]
    cfg = settings["config"]
    records = state["records"]
    if (summary.get("mode") != "local" or summary.get("split") != "TRAIN"
            or summary["mutations_attempted"] != settings["mutations"]
            or summary["seeds_attempted"] != len(settings["seeds"])
            or len(records) != summary["mutations_attempted"] + summary["seeds_attempted"]):
        raise ValueError("Final selection needs a completed local TRAIN run")
    from run_local_evolution import archive
    from foundation.panel_contract import sha256
    elites = archive(records)
    if not elites or [r["id"] for r in elites] != summary["elites"]:
        raise ValueError("Saved TRAIN elites disagree with the local run")
    panel = Path(os.environ.get("NABLA_REPLAY_PANEL_DIR") or cfg["data"]["panel_dir"]).resolve()
    if sha256(panel / "train.parquet") != settings["panel_sha256"]:
        raise ValueError("TRAIN panel differs from the one used for evolution")
    val_hash = sha256(panel / "val.parquet")
    cert = panel / "panel_contract.json"
    if cert.exists() and json.loads(cert.read_bytes())["parts"].get("val") != val_hash:
        raise ValueError("VAL panel differs from its certificate")
    synthetic = (panel / "BUILD.json").is_file() and json.loads((panel / "BUILD.json").read_bytes()).get("synthetic") is True
    if demo_fallback and not synthetic:
        raise ValueError("--demo-fallback requires a marked synthetic panel")
    # Reapply the settings recorded by the run, before importing date-dependent modules.
    apply_environment(cfg)
    os.environ["ALPHA_PANEL_DIR"] = str(panel)
    os.environ["ALPHA_PARTITION"] = "train_val"
    for k in ("trade_saturday", "trade_sunday", "sunday_metrics"):
        os.environ["ALPHA_" + k.upper()] = str(settings["calendar"][k])
    from foundation.splits import TRAIN_END, VAL_START, VAL_END, TEST_START
    vdates = pd.read_parquet(panel / "val.parquet", columns=[]).index.get_level_values("begin")
    if (vdates.empty or pd.Timestamp(state["train_last"]).normalize() >= vdates.min().normalize()
            or vdates.min().normalize() < VAL_START or vdates.max().normalize() > VAL_END
            or vdates.min().normalize() <= TRAIN_END or vdates.max().normalize() >= TEST_START):
        raise ValueError("The VAL dates must follow TRAIN and match data.val_start/val_end in the run config")
    from run_stage2 import main as stage2
    factors = []
    for row in elites:
        ident = row["id"]
        if not re.fullmatch(r"(?:seed|mutation)_[0-9]+", ident):
            raise ValueError(f"Invalid local elite ID {ident!r}")
        path = run / "candidates" / (ident + ".py")
        # Original seed hashes can differ from their UTF-8 working copy on Windows.
        if row.get("source_sha256") and sha256(path) != row["source_sha256"]:
            raise ValueError(f"Elite source changed after TRAIN scoring: {ident}")
        factors.append(dict(id=ident, source="seed" if "origin" in row else "evolved",
                            code=path.read_text(encoding="utf-8-sig"), metrics={"fitness": row["fitness"]}))
    gates = cfg.get("postrun", {}).get("gates", "research_relaxed")
    exp = int(sha256(run / "state.json")[:8], 16)
    args = ["--exp", str(exp), "--gates", gates]
    if demo_fallback:
        args += ["--allow-fallback"]
    stage2(args, out_dir=dest, archive=(factors, {"programs_stored": len(records)}))
    stage_file = dest / ("stage2_report_strong.json" if gates == "strong" else "stage2_report.json")
    report = json.loads(stage_file.read_bytes())
    ids = report["admitted"]
    if not ids:
        raise ValueError(f"Stage 2 admitted no factors. See {stage_file}")
    selection = dict(exp=exp, admitted=ids, n_admitted=len(ids), mode=report["mode"])
    evo = cfg["evolution"]
    meta = dict(exp_id=exp, fitness=evo["fitness"], fitness_book=evo.get("fitness_book", "b1"))
    (dest / "run_config.yaml").write_text(yaml.safe_dump({"data": cfg["data"]}), encoding="utf-8")
    provenance = dict(stage2_mode=report["mode"], synthetic=bool(synthetic),
                      train_sha256=settings["panel_sha256"], val_sha256=val_hash)
    config_path = cfg.get("postrun", {}).get("strategy_config") or ROOT / "configs/variants/finale.yaml"
    codes = {f["id"]: f["code"] for f in factors if f["id"] in ids}
    return meta, selection, report, codes, provenance, Path(config_path)
