#!/usr/bin/env python3
"""Build a portable pack, verify it, or bind it to a native run contract."""
import argparse
import difflib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from urllib.parse import urlsplit

import yaml

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"src"), str(ROOT/"src/gigaevo_core")]
from alpha_runtime.prompt_pack import (DATE, PROTECTED, ROLES, TEMPLATES, PromptPreferences, ResearchPlan, ResearchRequest,
    ResearchText, canonical, check_templates, digest, display_contract, generated_text, render,
    source_contract, verify, write_json)
from run_config import apply_environment, read_config
from alpha_runtime.evolution_brief import EvolutionBrief, compose, default_alpha_brief, load_pool, write_prompt
from alpha_runtime.prompt_pack import checked_preferences

SOURCE=ROOT/"src/gigaevo_core/gigaevo/prompts"


def route(cfg, model, registry):
    if not registry: raise ValueError("An operator-approved endpoint/model registry is required")
    approved=json.loads(Path(registry).read_text())["endpoints"]
    llm=cfg["llm"]
    url=llm["base_url"].rstrip("/")
    dest=urlsplit(url)
    if dest.scheme not in ("http","https") or not dest.hostname or dest.username or dest.password or dest.query or dest.fragment:
        raise ValueError("Invalid provider URL")
    if llm.get("transport") or llm.get("factory"):
        raise ValueError("This benchmark needs an observable OpenAI-compatible HTTP endpoint")
    matching=[r for r in approved if r["base_url"].rstrip("/")==url and model in r["model_ids"] and r["api_key_env"]==llm["api_key_env"]]
    if len(matching)!=1: raise ValueError("Endpoint/model is outside the operator registry")
    return matching[0]


def generate(cfg, model, strategy, request, task, folder, registry):
    import httpx
    from alpha_runtime import prompt_budget
    provider=route(cfg, model, registry)
    schema=ResearchText if strategy=="generative" else ResearchPlan
    llm=cfg["llm"]
    if DATE.search(task) or PROTECTED.search(task): raise ValueError("Restricted builder input")
    msgs=[{"role":"system","content":"Write English research guidance for one stock factor mutation. Return one JSON object matching the supplied schema. Only propose hypotheses using the effective inputs. Do not supply Python, settings, dates, instructions about the evaluator, or observed performance."},
          {"role":"user","content":canonical({"request":request.model_dump(),"task":task,"output_schema":schema.model_json_schema()}).decode()}]
    options=provider.get("builder_parameters", {})
    allowed={"max_tokens","reasoning_effort","json_object"}
    if not isinstance(options,dict) or not set(options)<=allowed:
        raise ValueError("Unknown builder parameter in registry")
    limit=options.get("max_tokens",650)
    if type(limit) is not int or not 1<=limit<=8192:
        raise ValueError("Invalid builder output budget")
    params=dict(temperature=0.4,max_tokens=limit)
    if "reasoning_effort" in options:
        if options["reasoning_effort"] not in ("low","medium","high"):
            raise ValueError("Invalid builder reasoning effort")
        params["reasoning_effort"]=options["reasoning_effort"]
    if options.get("json_object"):
        params["response_format"]={"type":"json_object"}
    payload=dict(model=model,messages=msgs,**params)
    if prompt_budget.enabled():
        payload.update(prompt_budget.provider_options())
    event=dict(model=model, revision=provider.get("revision"), parameters=params, generation_id=uuid.uuid4().hex)
    write_json(folder/"generation.json",event)
    from dotenv import dotenv_values
    token=os.environ.get(llm["api_key_env"]) or dotenv_values(ROOT/".env").get(llm["api_key_env"])
    if not token: raise ValueError("Selected credential environment variable is unset")
    write_json(folder/"builder-request.json",payload)
    # Retry one schema-invalid reply. Transport failures remain recorded, including known usage.
    for i in range(2):
        event_path=folder/f"builder-attempt-{i+1}.json"
        start=time.monotonic()
        record=dict(attempt=i+1,status="started")
        write_json(event_path,record)
        try:
            billing_id=f"{event['generation_id']}-{i+1}"
            prompt_budget.reserve(billing_id,payload,llm["base_url"].rstrip("/")+"/chat/completions")
            resp=httpx.post(llm["base_url"].rstrip("/")+"/chat/completions",json=payload,
                            headers={"Authorization":"Bearer "+token},timeout=llm.get("request_timeout",120),follow_redirects=False)
            resp.raise_for_status()
            raw=resp.json()
            prompt_budget.settle(billing_id,raw.get("usage"))
            content=raw["choices"][0]["message"]["content"]
            record.update(content=content,usage=raw.get("usage"),actual_model=raw.get("model"))
            result=generated_text(content,strategy)
        except Exception as exc:
            record.update(status="failed",error=type(exc).__name__,seconds=time.monotonic()-start)
            write_json(event_path,record)
            if i==0 and isinstance(exc,ValueError) and "content" in record: continue
            raise
        record.update(status="ok",seconds=time.monotonic()-start)
        write_json(event_path,record)
        return result,event
    raise AssertionError("unreachable")


def guarded_config(path):
    cfg=read_config(path)
    if cfg.get("postrun",{}).get("portfolio_oos") or cfg["evolution"].get("init_from"):
        raise ValueError("A native prompt pack requires a resolved external seed pool and closed holdout. For a single existing candidate use prepare --task with --parent.")
    return cfg


def execution_contract(cfg):
    evo=cfg["evolution"]
    data=cfg["data"]
    panel=Path(data["panel_dir"])
    extras=[cfg["postrun"]["strategy_config"]]
    cutout = data.get("fit_exclude")
    if cutout and Path(cutout).is_file():
        extras.append(cutout)
    elif cutout and ":" not in cutout:
        raise ValueError("Cutout manifest does not exist")
    return dict(data_hash=digest(canonical(data)), gates=cfg["postrun"]["gates"],
                evaluation=digest(canonical([cfg.get(k) for k in ("book_fitness","costs","calendar","universe")])),
                grid=digest(canonical({k:v for k,v in evo.items() if k in ("grid_mode","archive_grid","cell_capacity","cell_max_corr","turnover_penalty")})),
                train_val={k:digest((panel/(k+".parquet")).read_bytes()) for k in ("train","val")},
                strategy_and_cutout=[digest(Path(k).read_bytes()) for k in extras])


def prestart_preview(templates, task, contract):
    from gigaevo.programs.metrics.context import MetricsContext
    from gigaevo.programs.metrics.formatter import MetricsFormatter
    metrics = MetricsContext.model_validate(yaml.safe_load((contract/"metrics.yaml").read_text()))
    system = templates["mutation/system.txt"].format(
        task_description=task, metrics_description=MetricsFormatter(metrics).format_metrics_description())
    return system


def build(args, *, preferences=None, brief=None):
    from build_run_contract import build_contract,DEFAULT_SRC
    request=preferences if preferences is not None else ResearchRequest.model_validate(yaml.safe_load(args.request.read_text()))
    cfg=guarded_config(args.config)
    apply_environment(cfg)
    evo=cfg["evolution"]
    files={k:(SOURCE/k).read_text() for k in TEMPLATES}
    args.out.mkdir(mode=0o700,parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        contract=Path(tmp).resolve()/"contract"
        build_contract(fitness=evo["fitness"],pool=evo["seeds"],out=contract,src=DEFAULT_SRC,
                       fitness_book=evo["fitness_book"],contour=cfg["data"]["contour"])
        contract_info=source_contract(contract)
        binding=execution_contract(cfg)
        original=(contract/"task_description.txt").read_text()
        task=display_contract(original,args.strategy)
        if DATE.search(task) or PROTECTED.search(task): raise ValueError("Review effective task for restricted inputs")
        extra=""
        builder=None
        if args.strategy in ("generative","hybrid"):
            extra,builder=generate(cfg,args.builder_model or evo["model"],args.strategy,request,task,args.out,args.registry)
        if brief is None:
            templates = render(files, args.strategy, request, extra)
        else:
            templates = files.copy()
            instruction = compose(brief).rstrip()
            preference_text = checked_preferences(request)
            if preference_text:
                instruction += "\n\n" + preference_text
            # Only the native task and metrics are runtime format fields.
            literal = instruction.replace("{", "{{").replace("}", "}}")
            templates["mutation/system.txt"] = literal + "\n\n{task_description}\n\nPrimary score and diagnostics (optimize the primary score):\n{metrics_description}"

        check_templates(templates,files)
        for k,v in templates.items():
            dest=args.out/k
            dest.parent.mkdir(exist_ok=True)
            dest.write_text(v)
        (args.out/"task_description.txt").write_text(task)
        names=[*TEMPLATES,"task_description.txt"]
        version=digest((ROOT/"src/alpha_runtime/prompt_pack.py").read_bytes()+Path(__file__).read_bytes())
        identity=dict(format="evolution-prompt-pack/1",version=version,strategy=args.strategy,request=request.model_dump(),
                      contract=contract_info,execution=binding,files={k:digest((args.out/k).read_bytes()) for k in names},builder=builder)
        changes=[]
        for k in names:
            src=original if k=="task_description.txt" else files[k]
            changes.extend(difflib.unified_diff(src.splitlines(True),(args.out/k).read_text().splitlines(True),fromfile="original/"+k,tofile="pack/"+k))
        (args.out/"preview.diff").write_text("".join(changes))
        if preferences is not None:
            preview=prestart_preview(templates,task,contract)
            (args.out/"prompt.md").write_bytes(preview.encode("utf-8"))
            identity["files"]["prompt.md"] = digest(preview.encode())
        else:
            preview=(f"# Evolution prompt pack\n\nStrategy: {args.strategy}. Profile: {request.profile}.\n\n"
                     +json.dumps(contract_info["settings"],ensure_ascii=False,indent=2)+"\n\n"+templates["mutation/user.txt"]+"\n")
        (args.out/"preview.md").write_text(preview)
        for name in ("preview.md","preview.diff"):
            identity["files"][name]=digest((args.out/name).read_bytes())
        identity["original_templates"]={k:digest(v.encode()) for k,v in files.items()}
        m=dict(identity,pack_id=digest(canonical(identity)))
        write_json(args.out/"manifest.json",m)
        verify(args.out,contract)
    print(m["pack_id"])


def bind(args):
    m=verify(args.pack)
    already_bound = args.dest.is_dir() and verify(args.dest)["pack_id"] == m["pack_id"]
    actual = source_contract(args.contract)
    task_key = "task_description.txt"
    if already_bound and actual["sources"][task_key] == m["files"][task_key]:
        actual["sources"][task_key] = m["contract"]["sources"][task_key]
    if actual != m["contract"]:
        raise ValueError("Effective contract or seed hash differs from preview")
    if m["pack_id"] != args.expect or m["execution"] != execution_contract(guarded_config(args.config)):
        raise ValueError("Selected pack ID or protected study settings differ")
    if args.dest.exists():
        if verify(args.dest)["pack_id"]!=m["pack_id"]: raise ValueError("Run already bound to another pack")
    else:
        args.dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.dest.parent) as tmp:
            work=Path(tmp)/"pack"
            work.mkdir(mode=0o700)
            for name in [*m["files"], "manifest.json"]:
                src=args.pack/name
                if src.is_symlink() or args.pack.resolve() not in src.resolve().parents:
                    raise ValueError(f"Unexpected pack path: {name}")
                dst=work/name
                dst.parent.mkdir(exist_ok=True)
                shutil.copyfile(src,dst)
            if verify(work)["pack_id"]!=m["pack_id"]: raise ValueError("Pack changed during copy")
            work.rename(args.dest)
    # This file is per experiment; evaluator, panel and the source package stay untouched.
    shutil.copyfile(args.dest/"task_description.txt",args.contract/"task_description.txt")
    print(m["pack_id"])


def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="action",required=True)
    p=sub.add_parser("prepare",help="Prepare a pre-start prompt from the run configuration and optional supplied preferences")
    source=p.add_mutually_exclusive_group()
    source.add_argument("--config", type=Path, help="Native evolve_alpha run configuration")
    source.add_argument("--pool", type=Path, help="Nabla handoff pool.json for any strategy family")
    p.add_argument("--parent", type=Path, help="Include one existing candidate source in a portable mutation prompt")
    p.add_argument("--task", type=Path, help="Optional YAML describing the object, interface and objective")
    p.add_argument("--request", type=Path, help="Optional YAML with explicit prompt preferences")
    p.add_argument("--out", type=Path, help="Output directory (defaults to the pool manifest directory with --pool)")
    p.add_argument("--seeds", type=Path, action="append", help="Seed file, directory or manifest; repeat to combine sources")
    p.add_argument("--runner", choices=["local", "native", "handoff"], help="Prepare and check a run (default with --seeds: local)")
    p.add_argument("--panel", type=Path, help="Override the stock panel directory")
    p.add_argument("--mutations", type=int, help="Local mutation request limit (default 1)")
    p.add_argument("--name", type=int, help="Native experiment number (default: next free number)")
    p.set_defaults(strategy="template")
    launch = sub.add_parser("launch", help="Launch a previously prepared stock run")
    launch.add_argument("--prepared", type=Path, required=True)
    launch.add_argument("--dry-run", action="store_true")
    b=sub.add_parser("build",help="Reproduce experimental builder strategies in benchmark runs")
    b.add_argument("--config",type=Path,required=True)
    b.add_argument("--request",type=Path,required=True)
    b.add_argument("--strategy",choices=["template","generative","hybrid","clean","legacy_redacted"],default="template")
    b.add_argument("--out",type=Path,required=True)
    b.add_argument("--builder-model")
    b.add_argument("--registry",default=os.getenv("NABLA_MODEL_REGISTRY"))
    v=sub.add_parser("verify");v.add_argument("--pack",type=Path,required=True)
    v.add_argument("--with-mode", action="store_true", help="Also print prestart or benchmark for the launcher")
    f=sub.add_parser("bind");f.add_argument("--config",type=Path,required=True);f.add_argument("--expect",required=True);f.add_argument("--pack",type=Path,required=True);f.add_argument("--dest",type=Path,required=True);f.add_argument("--contract",type=Path,required=True)
    r=sub.add_parser("route");r.add_argument("--config",type=Path,required=True);r.add_argument("--registry",required=True);r.add_argument("--model")
    s=sub.add_parser("schema")
    s.add_argument("--prepare",action="store_true",help="Show the optional pre-start preferences")
    s.add_argument("--task",action="store_true",help="Show the strategy-independent task description")
    args=ap.parse_args()
    if args.action=="prepare":
        # A Nabla workstation may invoke this CLI from a different repository.
        for key in ("config", "pool", "task", "request", "out", "parent", "panel"):
            path = getattr(args, key)
            if path is not None:
                setattr(args, key, path.expanduser().resolve())
        args.seeds = [p.expanduser().resolve() for p in args.seeds or []]
        os.chdir(ROOT)
        brief = EvolutionBrief.model_validate(yaml.safe_load(args.task.read_text(encoding="utf-8-sig")) if args.task else {})
        if args.seeds or args.runner:
            from prepare_evolution import prepare
            return prepare(args, brief)
        if args.panel or args.name is not None or args.mutations is not None:
            ap.error("Specify --runner or --seeds to prepare an evolution")
        if not (args.out or args.pool): ap.error("prepare requires --out or --pool")
        if args.config:
            if args.parent: ap.error("The native engine supplies the current parent at each mutation; use --parent with a portable prompt")
            if any((brief.inputs,brief.output,brief.objective)): ap.error("The alpha configuration supplies inputs, output and objective; use subject, mutable or constraints to narrow the task")
            supplied = yaml.safe_load(args.request.read_text()) if args.request else {}
            build(args, preferences=PromptPreferences.model_validate(supplied), brief=brief)
        else:
            if args.request: ap.error("--request is for native alpha preferences; use --task for a portable prompt")
            if args.pool:
                brief, name = load_pool(args.pool, brief)
                out = args.out or args.pool.parent
            else:
                out, name = args.out, "prompt.md"
            if not args.task and not args.pool:
                brief = default_alpha_brief()
            prompt = compose(brief)
            if args.parent:
                code = args.parent.read_text(encoding="utf-8-sig")
                if not code.strip():
                    ap.error("Parent candidate source is empty")
                prompt += f"\nParent program ({args.parent.name}):\n" + code
            print(write_prompt(out/name, prompt))
    elif args.action=="launch":
        from prepare_evolution import run
        directory = args.prepared.resolve()
        manifest = json.loads((directory / "prepared.json").read_bytes())
        if manifest.get("format") != "prepared-evolution/1":
            ap.error("Expected a prepared-evolution/1 directory")
        run(directory, manifest, args.dry_run)
    elif args.action=="build": build(args)
    elif args.action=="bind": bind(args)
    elif args.action=="verify":
        manifest = verify(args.pack)
        mode = "prestart" if "prompt.md" in manifest["files"] else "benchmark"
        print(manifest["pack_id"] + (" " + mode if args.with_mode else ""))
    elif args.action=="schema":
        schema = EvolutionBrief if args.task else PromptPreferences if args.prepare else ResearchRequest
        print(json.dumps(schema.model_json_schema(),indent=2))
    else:
        cfg=guarded_config(args.config)
        route(cfg,args.model or cfg["evolution"]["model"],args.registry)
        print("Approved route")


if __name__=="__main__":
    try: main()
    except subprocess.CalledProcessError as exc: sys.exit(exc.returncode)
    except (ValueError,OSError,KeyError) as exc: sys.exit(str(exc))
