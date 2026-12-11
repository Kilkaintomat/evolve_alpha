"""Build the self-contained local GigaCode edition from this checkout."""
import argparse
from pathlib import Path
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW_SKILLS = ("idea-loop", "idea-research", "idea-review", "seed-implement", "seed-run", "evolution-prompt-builder",
                   "final-select", "evo-report", "evo-plot", "evo-launch")


def build(target):
    paths = [ROOT / p for p in (
        "configs/run_local.yaml", "configs/variants/finale.yaml",
        "docs/bank-demo.md", "nabla/experiments/demo/alpha158-seeds/source.md",
        "scripts/final_select.py", "scripts/local_admission.py", "scripts/refresh_plots.py",
        "scripts/run_stage2.py", "scripts/stage_finale.py", "scripts/finale_b2.py", "scripts/finale_evidence.py",
        "nabla/.agents/skills/final-select/scripts/select_portfolio.py", "nabla/src/alpha_factory/files.py",
        "src/factor_portfolio/vwap_execution.py", "src/factor_portfolio/tz_sim.py", "src/factor_portfolio/stage2_book.py",
        "src/factor_research/dedup.py", "src/factor_research/gate_registry.py",
        "src/factor_research/pool.py", "src/factor_research/signal_correlation.py", "requirements.local.txt", "NOTICE.md", "AUTHORS.md",
        "scripts/run_local_evolution.py", "scripts/local_mutation.py", "scripts/preflight.py",
        "scripts/evolution_prompt_builder.py", "scripts/evolution_seeds.py", "scripts/prepare_evolution.py",
        "nabla/scripts/evolution_engine.py", "nabla/integrations/gigaevo/README.md",
        "nabla/.agents/skills/evolution-prompt-builder/scripts/prepare.py",
        "nabla/.agents/skills/evolution-prompt-builder/scripts/idea_seeds.py",
        "nabla/.agents/skills/idea-research/USAGE.md", "nabla/.agents/skills/idea-review/USAGE.md",
        "nabla/.agents/skills/idea-review/scripts/loop.py", "nabla/.agents/skills/seed-implement/scripts/implement.py",
        "nabla/.agents/skills/seed-run/scripts/check.py", "nabla/strategies/pairs-minute/prompt-task.yaml",
        "nabla/strategies/pairs-minute/baseline/candidate.py", "scripts/run_config.py", "scripts/make_demo_data.py", "nabla/scripts/af.py",
        "nabla/src/alpha_factory/__init__.py", "nabla/.gigacode/skills/evo-local/SKILL.md",
        "src/seed_pools/__init__.py", "src/seed_pools/ops.py", "src/foundation/behavior_knots.json",
        "src/alpha_runtime/__init__.py", "src/alpha_runtime/evolution_brief.py", "src/alpha_runtime/prompt_pack.py",
        "src/factor_research/__init__.py", "src/factor_research/ic_metrics.py", "src/factor_research/leakcheck.py",
        "src/factor_portfolio/__init__.py", "src/factor_portfolio/topk_sim.py", "src/factor_portfolio/beta_neutral.py",
    )]
    reports = ROOT / "nabla/src/alpha_factory/evo"
    paths.extend(reports.glob("*.py"))
    paths.append(reports / "REPORT.template.md")
    for name in WORKFLOW_SKILLS:
        paths.append(ROOT / "nabla/.gigacode/skills" / ("nabla-" + name) / "SKILL.md")
        for agent in (".agents", ".gigacode"):
            paths.append(ROOT / "nabla" / agent / "skills" / name / "SKILL.md")
    demo = ROOT / "nabla/experiments/demo/alpha158-seeds"
    paths.extend(demo / name for name in ("KMID.py", "ROC5.py", "VMA5.py", "ideas.json", "pool.json"))
    paths.extend((ROOT / "src/foundation").glob("*.py"))
    paths.extend((ROOT / "src/alpha_factors").glob("*.py"))
    pool = ROOT / "src/seed_pools/alpha_448"
    paths.extend(pool.glob("*.py"))
    paths.extend([pool / "index.json", pool / "DEDUP_REPORT.md"])
    files = {p.relative_to(ROOT).as_posix(): p for p in paths}
    files[".gigacode/skills/evo-local/SKILL.md"] = ROOT / "nabla/.gigacode/skills/evo-local/SKILL.md"
    # GigaCode may open either the ZIP root or the nested Nabla workspace.
    root_cards = {}
    for name in (*WORKFLOW_SKILLS, *("nabla-" + skill for skill in WORKFLOW_SKILLS)):
        rel = f".gigacode/skills/{name}/SKILL.md"
        files[rel] = ROOT / "nabla" / rel
        root_cards[rel] = files[rel].read_text(encoding="utf-8").replace(
            "](../../../.agents/", "](../../../nabla/.agents/").rstrip() + "\n\nВыполняй команды скилла из каталога `nabla`.\n"

    files["nabla/src/alpha_factory/cli.py"] = ROOT / "nabla/src/alpha_factory/local_cli.py"
    files["README.md"] = ROOT / "docs/local-evolution.md"
    target = Path(target).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        pending = Path(scratch) / "local.zip"
        with zipfile.ZipFile(pending, "w") as z:
            for name, path in sorted(files.items()):
                entry = zipfile.ZipInfo("nabla-local/" + name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                data = root_cards[name].encode("utf-8") if name in root_cards else path.read_bytes()
                z.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
        pending.replace(target)
    print(f"{target} ({target.stat().st_size} bytes)")


def build_parent_skills(target):
    """Register the demo skills in a GigaCode workspace containing evolve_alpha/."""
    target = Path(target).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        pending = Path(scratch) / "skills.zip"
        with zipfile.ZipFile(pending, "w") as archive:
            for name in WORKFLOW_SKILLS:
                rel = f".gigacode/skills/nabla-{name}/SKILL.md"
                card = (ROOT / "nabla" / rel).read_text(encoding="utf-8")
                card = card.replace("](../../../.agents/", "](../../../evolve_alpha/nabla/.agents/")
                card += "\nРабочий каталог Наблы в этом проекте — `evolve_alpha/nabla`, корень движка — `evolve_alpha`.\n"
                archive.writestr(zipfile.ZipInfo(rel), card.encode(), compress_type=zipfile.ZIP_DEFLATED)
            archive.writestr(zipfile.ZipInfo("NABLA-DEMO.md"), (ROOT / "docs/bank-demo.md").read_bytes(),
                             compress_type=zipfile.ZIP_DEFLATED)
        pending.replace(target)
    print(f"{target} ({target.stat().st_size} bytes)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--parent-skills", action="store_true", help="Build only GigaCode cards for a parent workspace")
    args = ap.parse_args()
    if args.parent_skills:
        build_parent_skills(args.out)
    else:
        build(args.out)
