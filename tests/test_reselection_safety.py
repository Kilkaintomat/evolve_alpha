"""Bad selection parameters must not destroy a previously completed run."""
import json
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]


def stage2(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("ALPHA_")}
    env["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts/run_stage2.py"), "--exp", "999999",
         "--check-args-only", *args], env=env, capture_output=True, text=True, timeout=30)


def test_effective_thresholds_without_data():
    result = stage2("--gates", "paper_strict", "--tstat-gate", "3.5")
    assert result.returncode == 0, result.stderr
    params = json.loads(result.stdout)
    assert params["tstat_gate"] == 3.5
    assert params["strict"] and params["hole_sign_alpha"] == 0.30


@pytest.mark.parametrize("args", [
    ("--tstat-gate", "nan"), ("--dsr-gate", "inf"), ("--fdr-q", "0"),
    ("--hole-sign-alpha", "1.1"), ("--full-span-year-frac", "-0.1"),
    ("--autocorr-gate", "-2"), ("--top", "-1"), ("--fallback-top", "0"),
])
def test_invalid_thresholds_fail_before_data(args):
    result = stage2(*args)
    assert result.returncode == 2
    assert args[0] in result.stderr and "Traceback" not in result.stderr


@pytest.mark.parametrize("script", ["reselect.sh", "postrun_alpha.sh"])
def test_missing_argument_does_not_loop(script):
    result = subprocess.run(["bash", str(ROOT / "scripts" / script), "--exp"],
                            capture_output=True, text=True, timeout=3)
    assert result.returncode != 0 and "требуется значение" in result.stderr


@pytest.fixture
def saved_run(tmp_path):
    (tmp_path / "scripts").mkdir()
    for name in ("reselect.sh", "postrun_alpha.sh"):
        shutil.copyfile(ROOT / "scripts" / name, tmp_path / "scripts" / name)
    (tmp_path / "scripts/run_stage2.py").symlink_to(ROOT / "scripts/run_stage2.py")
    (tmp_path / "src").symlink_to(ROOT / "src", target_is_directory=True)
    (tmp_path / ".venv").symlink_to(ROOT / ".venv", target_is_directory=True)
    exp = tmp_path / "experiments/exp_1001"
    (exp / "all_elites").mkdir(parents=True)
    (tmp_path / "contract").mkdir()
    (exp / "run_meta.json").write_text(json.dumps({
        "fitness": "f2_ic", "contract_dir": str(tmp_path / "contract")}))
    (exp / "stage2_report.json").write_text('{"admitted": ["previous"]}')
    (exp / "REPORT.md").write_text("previous report")
    return tmp_path, exp


@pytest.mark.parametrize("override", ["--fdr-q nan", "--exp 42", "--gates=strong", "--help"])
def test_reselect_rejects_before_mutation(saved_run, override):
    root, exp = saved_run
    before = {p.name: p.read_bytes() for p in exp.iterdir() if p.is_file()}
    result = subprocess.run(["bash", "scripts/reselect.sh", "--exp", "1001",
                             "--stage2-args", override], cwd=root,
                            capture_output=True, text=True, timeout=30)
    assert result.returncode != 0
    assert not (exp / "selection_runs").exists()
    assert before == {p.name: p.read_bytes() for p in exp.iterdir() if p.is_file()}


def test_dry_reselection_restores_passport_not_shell(saved_run):
    root, exp = saved_run
    env = dict(os.environ, ALPHA_FITNESS_METRIC="invalid", ALPHA_FITNESS_BOOK="invalid")
    result = subprocess.run(["bash", "scripts/reselect.sh", "--exp", "1001", "--dry-run"],
                            cwd=root, env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    assert "[dry-run]" in result.stdout
    assert not (exp / "selection_runs").exists()


def test_failed_stage2_stops_dependent_stages(saved_run):
    root, exp = saved_run
    # /tmp may be mounted noexec. Keep the real interpreter and replace its input.
    fake = root / "scripts/run_stage2.py"
    fake.unlink()
    fake.write_text('import sys\nfrom pathlib import Path\n'
                    'Path("calls.log").write_text(" ".join(sys.argv)+"\\n")\nsys.exit(7)\n')
    result = subprocess.run([
        "bash", "scripts/postrun_alpha.sh", "--exp", "1001", "--objective", "f2_ic",
        "--contract-dir", str(root / "contract"), "--no-redis", "--force"],
        cwd=root, capture_output=True, text=True, timeout=5)
    assert result.returncode != 0 and "stage2 FAILED" in result.stdout
    assert (root / "calls.log").read_text().splitlines() == [
        "scripts/run_stage2.py --exp 1001 --gates ensemble --book long_only"]
    assert (exp / "REPORT.md").read_text() == "previous report"


@pytest.mark.parametrize("override,executable,expected", [
    (None, True, 0), (None, False, 1), ("/missing/explicit/redis", True, 1)])
def test_environment_finds_venv_redis(tmp_path, monkeypatch, override, executable, expected):
    spec = importlib.util.spec_from_file_location("check_environment", ROOT / "scripts/check_environment.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    redis = tmp_path / ".venv/bin/redis-server"
    redis.parent.mkdir(parents=True)
    if executable:
        # Use an executable on its original mount, including with noexec /tmp.
        redis.symlink_to(sys.executable)
    else:
        redis.write_text("not executable")
        redis.chmod(0o644)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(module.shutil, "which", lambda name: None)
    monkeypatch.setattr(sys, "argv", ["check_environment.py", "--evolution"])
    monkeypatch.setattr("alpha_runtime.llm.check_access_config", lambda: None)
    monkeypatch.setattr("alpha_runtime.reproducibility.check_resources", lambda root: {})
    if override:
        monkeypatch.setenv("ALPHA_REDIS_SERVER", override)
    else:
        monkeypatch.delenv("ALPHA_REDIS_SERVER", raising=False)
    assert module.main() == expected
