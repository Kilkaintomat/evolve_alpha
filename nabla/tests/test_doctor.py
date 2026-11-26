"""Exercise connector preflight through the same entry point used on a workstation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DoctorTest(unittest.TestCase):
    def test_clickhouse_profile_and_secrets(self):
        profiles = json.loads((ROOT / "config/data.example.json").read_text())
        profile = profiles["clickhouse"]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "profile.json"
            path.write_text(json.dumps(profiles))
            args = [sys.executable, str(ROOT / "scripts/af.py"), "doctor",
                    "--source", "clickhouse", "--profile-file", str(path)]
            env = dict(os.environ)
            for field in ("host_env", "username_env", "password_env"):
                env[profile[field]] = "private-test-value"
            good = subprocess.run(args, env=env, capture_output=True, text=True)
            self.assertEqual(good.returncode, 0, good.stdout)
            del env[profile["password_env"]]
            bad = subprocess.run(args, env=env, capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("password_env", bad.stdout)
            for result in (good, bad):
                self.assertNotIn("private-test-value", result.stdout + result.stderr)
