"""Exercise an unpacked local edition against a loopback chat API from its Windows venv."""
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
from threading import Thread
from http.server import BaseHTTPRequestHandler
from socketserver import TCPServer
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import yaml


class Model(BaseHTTPRequestHandler):
    requests = 0
    messages = None

    def do_POST(self):
        doc = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if (self.path != "/v1/chat/completions" or doc["model"] != "windows-smoke"
                or self.headers.get("Authorization") != "Bearer loopback-only"
                or "trade_saturday=0, trade_sunday=0" not in doc["messages"][0]["content"]):
            self.send_error(400)
            return
        type(self).requests += 1
        type(self).messages = doc["messages"]
        result = {"choices": [{"message": {"content": '{"expression":"RANK(TS_MEAN(parent, 3))"}'},
                               "finish_reason": "stop"}]}
        body = json.dumps(result).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def check_selected_report(root):
    """Exercise the combined checkout on the same synthetic panel as the local edition."""
    repo = Path(__file__).resolve().parents[1]
    run = root / "архив" / "exp_123"
    factor = run / "all_elites" / "price_factor" / "strategy.py"
    factor.parent.mkdir(parents=True)
    factor.write_text("def entrypoint(panel):\n    return panel.close.unstack('secid').pct_change(5)\n", encoding="utf-8")
    selection = {"exp": 123, "admitted": ["price_factor"], "n_admitted": 1}
    meta = {"exp_id": 123, "fitness": "f2_ic", "panel_dir": "old-panel",
            "runtime_env": {"ALPHA_TRAIN_END": "2020-12-31", "ALPHA_VAL_START": "2021-01-01",
                            "ALPHA_VAL_END": "2021-06-30", "ALPHA_SIM_START": "2018-01-02", "ALPHA_UNIVERSE": "listed"}}
    for file, data in {"selection_no_cluster": selection, "stage2_report": selection, "run_meta": meta,
                       "run_status": {"evolution_exit_code": 0, "export_exit_code": 0}}.items():
        (run / (file + ".json")).write_text(json.dumps(data), encoding="utf-8")
    cfg = yaml.safe_load((repo / "configs/variants/finale.yaml").read_bytes())
    cfg["strategy"]["selection"]["mode"] = "all_admitted"
    (run / "finale_config.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    out = run / "final_select" / "b2"
    env = dict(os.environ, NABLA_REPLAY_PANEL_DIR=str(root / "data/demo"), NABLA_EVOLVE_ROOT=str(repo))
    script = repo / "nabla/.agents/skills/final-select/scripts/select_portfolio.py"
    subprocess.run([sys.executable, "-X", "utf8", str(script), "--run", str(run), "--out", str(out)], env=env, check=True)
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(repo / "start-nabla.ps1"),
                    "evo-report", "--input", str(out), "--out", str(out / "report"),
                    "--format", "both", "--human-detail", "both"], check=True)
    manifest = json.loads((out / "manifest.json").read_bytes())
    report = json.loads((out / "report/report.json").read_bytes())
    assert manifest["primary_journal"] == report["selection"]["primary_journal"]
    assert manifest["execution_book"] == report["protocol"]["execution_book"] == "b2"
    assert not report["windows"][2]["metrics"]
    for name in ("SUMMARY.pdf", "REPORT.pdf"):
        assert (out / "report" / name).read_bytes().startswith(b"%PDF")


def check_idea_loop(root):
    """Exercise only the installed scripts, seed code and model-free TRAIN path."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nabla/tests"))
    from test_idea_loop_seeds import write_loop

    nabla = root / "nabla"
    skills = nabla / ".agents/skills"
    names = ("idea-loop", "idea-research", "idea-review", "seed-implement", "seed-run",
             "evolution-prompt-builder", "evo-launch", "final-select", "evo-report", "evo-plot")

    def check_card(workspace, name, target):
        card = workspace / ".gigacode/skills" / name / "SKILL.md"
        header, body = card.read_text(encoding="utf-8").split("---", 2)[1:]
        assert yaml.safe_load(header)["name"] == name
        link = body.split("](", 1)[1].split(")", 1)[0]
        assert (card.parent / link).resolve() == target and target.is_file()

    for name in names:
        for workspace in (root, nabla):
            for alias in (name, "nabla-" + name):
                check_card(workspace, alias, skills / name / "SKILL.md")

    # The bank opens its parent project with another provider's idea-loop already present.
    with TemporaryDirectory() as tmp:
        parent = Path(tmp).resolve()
        existing = parent / ".gigacode/skills/idea-loop/SKILL.md"
        existing.parent.mkdir(parents=True)
        existing.write_text("existing workspace skill", encoding="utf-8")
        with ZipFile(Path(__file__).resolve().parents[1] / "bank-transfer/gigacode-project-skills.zip") as addon:
            assert set(addon.namelist()) == {"NABLA-DEMO.md", *(
                f".gigacode/skills/nabla-{name}/SKILL.md" for name in names)}
            addon.extractall(parent)
        assert existing.read_text(encoding="utf-8") == "existing workspace skill"
        for name in names:
            target = parent / "evolve_alpha/nabla/.agents/skills" / name / "SKILL.md"
            target.parent.mkdir(parents=True)
            shutil.copyfile(skills / name / "SKILL.md", target)
            check_card(parent, "nabla-" + name, target)

    study = root / "исследование"
    result = write_loop(study, skills / "idea-review/scripts/loop.py",
                        [("body", "Subtract open from close and divide by open")], workspace=nabla)
    drafts = root / "три сида"
    implement = [sys.executable, "-X", "utf8", str(skills / "seed-implement/scripts/implement.py"),
                 "--loop", str(result), "--out", str(drafts)]
    pending = subprocess.run(implement, cwd=nabla, capture_output=True)
    assert pending.returncode and (drafts / "seed-plan.json").is_file()
    (drafts / "seed_0001.py").write_text(
        "def entrypoint(panel):\n    return panel['close'].unstack('secid').diff().rank(axis=1, pct=True)\n", encoding="utf-8")
    shutil.copyfile(nabla / "experiments/demo/alpha158-seeds/KMID.py", drafts / "seed_0003.py")
    pool = Path(subprocess.check_output(implement, cwd=nabla, encoding="utf-8").strip())
    assert [(p["id"], p["round"]) for p in json.loads(pool.read_bytes())["parents"]] == [
        ("text", 1), ("revise", 2), ("body", 1)]
    out = root / "оценка сидов"
    subprocess.run([sys.executable, "-X", "utf8", str(skills / "seed-run/scripts/check.py"),
                    "--pool", str(pool), "--panel", str(root / "data/demo"), "--out", str(out)], cwd=nabla, check=True)
    metrics = json.loads((out / "run/summary.json").read_bytes())
    assert metrics["seeds_scored"] == metrics["seeds_attempted"] == 3 and metrics["mutations_attempted"] == 0
    return pool


def main():
    root = Path.cwd()
    cfg = yaml.safe_load((root / "configs/run_local.yaml").read_text(encoding="utf-8"))
    pair = root / "nabla/strategies/pairs-minute"
    parent = pair / "baseline/candidate.py"
    prompt_dir = root / "промпт пары"
    subprocess.run([sys.executable, "-X", "utf8", "scripts/evolution_prompt_builder.py", "prepare",
                    "--task", str(pair / "prompt-task.yaml"), "--parent", str(parent),
                    "--out", str(prompt_dir)], check=True)
    prompt = (prompt_dir / "prompt.md").read_text(encoding="utf-8")
    assert "final_marked_pl" in prompt and "B2" not in prompt and prompt.endswith(parent.read_text(encoding="utf-8"))
    with TCPServer(("127.0.0.1", 0), Model) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        cfg["data"].update(sim_start="2018-01-02", train_end="2020-12-31", val_start="2021-01-01",
                           val_end="2021-06-30", test_start="2021-07-01", test_end="2021-12-31")
        cfg["evolution"]["model"] = "windows-smoke"
        cfg["llm"].update(base_url=f"http://127.0.0.1:{server.server_address[1]}/v1",
                          api_key_env="NABLA_WINDOWS_TEST_KEY")
        config = root / "конфиг теста.yaml"
        config.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
        out = root / "результаты модели" / "run"
        env = dict(os.environ, NABLA_WINDOWS_TEST_KEY="loopback-only", NO_PROXY="127.0.0.1")
        cli = [sys.executable, "-X", "utf8", "nabla/scripts/af.py", "evo-local"]
        builder = [sys.executable, "-X", "utf8", "nabla/.agents/skills/evolution-prompt-builder/scripts/prepare.py"]
        try:
            default = subprocess.check_output([*cli, "--panel", "data/demo", "--out", str(out),
                                               "--mutations", "0", "--dry-run"], env=env)
            assert json.loads(default)["available"] == 448
            pool = check_idea_loop(root)
            subprocess.run([*builder, "--config", str(config), "--panel", "data/demo",
                            "--mutations", "1", "--seeds", str(pool), "--out", str(out.parent)], env=env, check=True)
            assert Model.requests == 0 and not out.exists()
            subprocess.run([*builder, "launch", "--prepared", str(out.parent)], env=env, check=True)
            subprocess.run([*cli, "--config", str(out.parent / "run.yaml"), "--prompt", str(out.parent / "prompt.md"),
                            "--out", str(out), "--mutations", "1", "--resume"], env=env, check=True)
            result = json.loads((out / "summary.json").read_text(encoding="utf-8"))
            assert result["pool_size"] == result["seeds_scored"] == 3, result
            assert result["mutations_scored"] == 1 and Model.requests == 1, result
            system, user = [m["content"] for m in Model.messages]
            assert "B2" in system and "mean cross-sectional RankIC" in user
            parents = [p for p in (out / "candidates").glob("*.py") if f"Parent {p.stem} " in user]
            assert len(parents) == 1 and user.endswith(parents[0].read_text(encoding="utf-8"))
            assert (out / "best.py").is_file()
        finally:
            server.shutdown()
            thread.join()
    selected = root / "итог B2"
    final = root / "nabla/.agents/skills/final-select/scripts/select_portfolio.py"
    subprocess.run([sys.executable, "-X", "utf8", str(final), "--run", str(out), "--out", str(selected),
                    "--demo-fallback", "--mode", "all"], check=True)
    manifest = json.loads((selected / "manifest.json").read_bytes())
    admission = json.loads((selected / "stage2_report.json").read_bytes())
    assert manifest["status"] == "ok" and manifest["stage2_mode"] == admission["mode"]
    assert set(manifest["factors_sha256"]) == set(admission["admitted"]) <= set(result["elites"])
    tool = [sys.executable, "-X", "utf8", str(root / "nabla/scripts/af.py")]
    report = selected / "report"
    subprocess.run([*tool, "evo-report", "--input", str(selected), "--out", str(report),
                    "--format", "both", "--human-detail", "both"], check=True)
    snapshot = json.loads((report / "report.json").read_bytes())
    assert snapshot["protocol"]["execution_book"] == "b2" and not snapshot["windows"][2]["metrics"]
    assert snapshot["selection"]["primary_journal"] == manifest["primary_journal"]
    assert snapshot["selection"]["stage2_mode"] == manifest["stage2_mode"]
    for name in ("SUMMARY.pdf", "REPORT.pdf"):
        assert (report / name).read_bytes().startswith(b"%PDF")
    plots = selected / "plots"
    subprocess.run([*tool, "evo-plot", "--input", str(report / "report.json"), "--out", str(plots),
                    "--kind", "horizon", "--kind", "drawdown"], check=True)
    assert all(any(plots.rglob(name)) for name in ("horizon.png", "drawdown.png"))
    if os.name == "nt":
        check_selected_report(root)


if __name__ == "__main__":
    main()
