"""Sequential alpha evolution on this computer. GigaCode calls this command directly."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import importlib
import json
import math
import os
from pathlib import Path
import random
import sys
import tempfile

from local_mutation import candidate_source, messages
from preflight import check_seeds, pool_files, ROOT
from run_config import apply_environment, read_config


def atomic_write(path, text):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as stream:
        tmp = Path(stream.name)
    try:
        with tmp.open("w", encoding="utf-8") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def save(path, value):
    atomic_write(path, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def archive(records):
    cells = {}
    for record in records:
        if record["status"] != "scored":
            continue
        cell = tuple(record["cell"])
        if cell not in cells or record["fitness"] > cells[cell]["fitness"]:
            cells[cell] = record
    return list(cells.values())


def score(panel, path, grid):
    from foundation.behavior_axes import AXES

    rows, errors = check_seeds(panel, [path], fitness=True)
    if errors:
        return {"status": "rejected", "error": errors[0]}
    metrics = rows[0]["metrics"]
    fitness = float(metrics["fitness"])
    axes = [float(metrics[name]) for name in AXES]
    if not all(map(math.isfinite, [fitness, *axes])):
        return {"status": "rejected", "error": "Nonfinite fitness or behavior axis"}
    cell = [min(width - 1, max(0, math.floor(value * width))) for value, width in zip(axes, grid)]
    return {"status": "scored", "fitness": fitness, "cell": cell}


class Model:
    def __init__(self, cfg, model):
        import httpx

        self.model = model
        self.options = cfg
        self.transport = None
        self.client = None
        if cfg.get("factory"):
            raise ValueError("For local calls use llm.base_url or llm.transport")
        if cfg.get("transport"):
            module, name = cfg["transport"].split(":")
            self.transport = getattr(importlib.import_module(module), name)(
                model=model, temperature=cfg.get("temperature", 0.7),
                max_tokens=cfg.get("max_tokens", 1000), request_timeout=cfg.get("request_timeout", 90))
        else:
            key_name = cfg.get("api_key_env", "OPENROUTER_API_KEY")
            key = os.environ.get(key_name)
            if not key:
                raise ValueError(f"Set {key_name} in the environment")
            self.client = httpx.Client(headers={"Authorization": "Bearer " + key},
                                       timeout=cfg.get("request_timeout", 90), follow_redirects=False)

    def propose(self, prompt):
        payload = {"model": self.model, "messages": prompt,
                   "temperature": self.options.get("temperature", 0.7),
                   "max_tokens": self.options.get("max_tokens", 1000)}
        if self.transport is not None:
            answer = self.transport.complete(dict(payload, timeout=self.options.get("request_timeout", 90),
                                                   response_schema=None))
            text = answer["content"]
        else:
            url = self.options["base_url"].rstrip("/") + "/chat/completions"
            response = self.client.post(url, json=payload)
            response.raise_for_status()
            answer = response.json()["choices"][0]
            text = answer["message"]["content"]
        if answer.get("finish_reason") in ("length", "max_tokens", "content_filter"):
            raise ValueError("Model reply was truncated or filtered")
        text = text.strip()
        if text.startswith("```") and text.endswith("```"):
            text = text.split("\n", 1)[1][:-3].strip()
        return json.loads(text)["expression"]

    def close(self):
        if self.client is not None:
            self.client.close()


def prepare(args):
    from alpha_runtime.evolution_brief import BASE_PROMPT
    from foundation.panel_contract import VERSION, sha256

    cfg = read_config(args.config)
    evo, data = cfg["evolution"], cfg["data"]
    if args.panel:
        data["panel_dir"] = str(args.panel)
    data["panel_dir"] = str(Path(data["panel_dir"]).resolve())
    if evo.get("init_from") or evo.get("grid_mode", "fixed") != "fixed" or evo.get("cell_capacity", 1) != 1:
        raise ValueError("Local runs use a seed pool and one elite per fixed cell")
    files = pool_files(evo["seeds"])
    selected = files[:args.seed_limit]
    grid = evo.get("archive_grid", [8, 10, 6])
    if len(grid) != 3 or any(type(n) is not int or n < 1 for n in grid):
        raise ValueError("archive_grid must have three positive dimensions")
    train = Path(data["panel_dir"]) / "train.parquet"
    if not train.is_file():
        raise ValueError(f"Training panel is missing: {train}")
    train_sha = sha256(train)
    cert = train.with_name("panel_contract.json")
    if cert.exists():
        declared = json.loads(cert.read_text(encoding="utf-8"))
        if (declared.get("version") != VERSION or declared.get("parts", {}).get("train") != train_sha
                or declared.get("contour") != data.get("contour", "daily")):
            raise ValueError("Training panel differs from its panel_contract.json")
    brief = args.prompt.read_text(encoding="utf-8").strip() if args.prompt else BASE_PROMPT
    if args.prompt and "\nParent program (" in brief:
        raise ValueError("Use a reusable prompt prepared without --parent; evo-local supplies each selected parent.")
    if not brief:
        raise ValueError("Empty mutation prompt")
    cutout = data.get("fit_exclude")
    if cutout and Path(cutout).is_file():
        data["fit_exclude"] = json.loads(Path(cutout).read_text(encoding="utf-8"))["alpha_fit_exclude"]
    settings = {"config": cfg, "panel_sha256": train_sha, "pool_size": len(files),
                "seeds": {p.name: sha256(p) for p in selected}, "mutations": args.mutations,
                "brief": brief, "format_version": 1}
    return settings, selected, grid


def evolve(args, settings, files, grid, resources):
    cfg = settings["config"]
    evo = cfg["evolution"]
    from foundation.trading_calendar import policy
    from foundation.panel_contract import sha256
    apply_environment(cfg)
    state_path = args.out / "state.json"
    if args.resume:
        state = json.loads(state_path.read_text(encoding="utf-8"))
        previous = state["settings"]
        if "calendar" not in previous:
            # Older local runs always allowed Saturday, even when Sunday was closed.
            os.environ.setdefault("ALPHA_TRADE_SATURDAY", "true")
            previous["calendar"] = dict(policy(), trade_saturday=True)
    settings["calendar"] = policy()
    if args.resume and state["settings"] != settings:
        raise ValueError("Resume requires the original config, execution calendar, TRAIN data, seeds, prompt and mutation limit")
    os.environ["ALPHA_FITNESS_PARTITION"] = "train"
    os.environ["ALPHA_PARTITION"] = "train"
    os.environ["ALPHA_FITNESS_END"] = min(str(cfg["data"].get("train_end", "2022-12-31")),
                                         os.environ.get("ALPHA_FITNESS_END") or "9999-12-31")
    os.environ.pop("ALPHA_CLONE_CACHE", None)
    from alpha_factors.context import build_context
    from foundation.data_schema import validate_panel
    panel = build_context()
    if panel.empty:
        raise ValueError("Training panel is empty after the configured cut")
    validate_panel(panel, source="local TRAIN")
    output = args.out
    if not args.resume:
        if any(p.name != ".lock" for p in output.iterdir()):
            raise ValueError("Output exists. Choose a new directory or pass --resume")
        state = {"settings": settings, "records": [], "train_last": str(panel.index.get_level_values("begin").max())}
        save(state_path, state)
    records = state["records"]
    model = None
    if args.mutations and len(records) < len(files) + args.mutations:
        model = Model(cfg["llm"], evo["model"])
        resources.callback(model.close)
    sources = output / "candidates"
    sources.mkdir(exist_ok=True)
    for index, seed in enumerate(files):
        if index < len(records):
            continue
        ident = f"seed_{index + 1:04d}"
        path = sources / (ident + ".py")
        atomic_write(path, seed.read_text(encoding="utf-8"))
        records.append(dict(id=ident, origin=seed.name, source_sha256=sha256(path), **score(panel, path, grid)))
        save(state_path, state)
    elites = archive(records)
    if not elites:
        raise ValueError(f"No valid seeds. See {state_path}")
    for step in range(1, args.mutations + 1):
        if len(records) >= len(files) + step:
            continue
        parent = random.Random(evo.get("random_seed", 42) + step).choice(elites)
        parent_source = (sources / (parent["id"] + ".py")).read_text(encoding="utf-8")
        prompt = messages(settings["brief"], parent, parent_source, evo.get("fitness", "f2_ic"),
                          evo.get("fitness_book", "b1"))
        item = {"id": f"mutation_{step:04d}", "parent": parent["id"], "status": "interrupted"}
        records.append(item)
        # Reserve the attempt before sending. A resume never repeats a potentially billed request.
        save(state_path, state)
        try:
            proposal = model.propose(prompt)
        except (ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            item.update(status="rejected", error=f"Invalid model reply: {exc}")
        except Exception as exc:
            item.update(status="provider_error", error=type(exc).__name__ + ": " + str(exc))
            save(state_path, state)
            raise RuntimeError(f"Model request failed. {item['error']}; state: {state_path}") from exc
        else:
            try:
                code = candidate_source(parent_source, proposal, step)
                path = sources / (item["id"] + ".py")
                atomic_write(path, code)
                item.update(expression=proposal, source_sha256=sha256(path), **score(panel, path, grid))
            except (SyntaxError, ValueError, TypeError, RecursionError) as exc:
                item.update(status="rejected", error=str(exc))
        save(state_path, state)
        elites = archive(records)
    best = max(elites, key=lambda row: row["fitness"])
    atomic_write(output / "best.py", (sources / (best["id"] + ".py")).read_text(encoding="utf-8"))
    result = {"mode": "local", "split": "TRAIN", "train_last": state["train_last"],
              "pool_size": settings["pool_size"], "seeds_scored": sum(x["status"] == "scored" for x in records[:len(files)]),
              "seeds_attempted": len(files), "mutations_attempted": len(records) - len(files),
              "mutations_scored": sum(x["status"] == "scored" for x in records[len(files):]),
              "occupied_cells": len(elites), "best": best, "elites": [x["id"] for x in elites]}
    save(output / "summary.json", result)
    print(json.dumps(result, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/run_local.yaml")
    parser.add_argument("--panel", type=Path, help="directory containing train.parquet")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--seed-limit", type=int, help="use only the first N seeds in filename order")
    parser.add_argument("--mutations", required=True, type=int, help="maximum number of model requests, 0 for seeds only")
    parser.add_argument("--prompt", type=Path, help="mutation prompt.md from prompt-builder")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.mutations < 0 or (args.seed_limit is not None and args.seed_limit <= 0):
        parser.error("mutations must be nonnegative and seed-limit positive")
    args.config, args.out = args.config.resolve(), args.out.resolve()
    if args.panel:
        args.panel = args.panel.resolve()
    if args.prompt:
        args.prompt = args.prompt.resolve()
    os.chdir(ROOT)
    settings, files, grid = prepare(args)
    cfg = settings["config"]
    if args.dry_run:
        print(json.dumps({"pool": cfg["evolution"]["seeds"], "available": settings["pool_size"],
                          "selected": len(files), "max_requests": args.mutations, "model": cfg["evolution"]["model"],
                          "panel": cfg["data"]["panel_dir"], "out": str(args.out)}, ensure_ascii=False))
        return
    from filelock import FileLock
    args.out.mkdir(parents=True, exist_ok=True)
    with FileLock(str(args.out / ".lock"), timeout=0), ExitStack() as resources:
        evolve(args, settings, files, grid, resources)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, RuntimeError, TimeoutError) as exc:
        sys.exit(str(exc))
