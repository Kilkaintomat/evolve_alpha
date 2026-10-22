#!/usr/bin/env python
"""Copy the corrected Exp44 hourly source and optionally causal NHF features over SSH.

Requires an existing SSH/PAM setup. Remote operations only read data; no evolution
process is started or stopped. Credentials and SSH configuration are not stored here.
"""
import argparse
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", required=True, help="configured SSH alias, e.g. airi-ecs")
    ap.add_argument("--source", required=True, help="remote panel_hourly_calendar_safe directory")
    ap.add_argument("--out", type=Path, default=Path("data/panel_hourly_source"))
    ap.add_argument("--nhf-source", help="optional remote NHFData_data directory")
    ap.add_argument("--nhf-archive", type=Path, default=Path("data/nhf_source/features.tar"))
    ap.add_argument("--remote-python", default="python3", help="remote Python with pandas and pyarrow")
    ap.add_argument("--lag-minutes", type=int, default=30)
    a = ap.parse_args()
    if a.host.startswith("-"):
        ap.error("--host must be an SSH hostname/alias")
    if a.out.exists() and any(a.out.iterdir()):
        ap.error(f"{a.out} is not empty; choose a new source directory")
    if a.nhf_source and a.nhf_archive.exists():
        ap.error(f"{a.nhf_archive} already exists; choose a new archive path")
    ssh = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", a.host]
    names = ["train.parquet", "val.parquet", "test.parquet", "split_units.json"]
    with tempfile.TemporaryFile() as tmp:
        subprocess.run([*ssh, shlex.join(["tar", "-cf", "-", "-C", a.source, *names])], stdout=tmp, check=True)
        tmp.seek(0)
        with tarfile.open(fileobj=tmp) as archive:
            a.out.mkdir(parents=True, exist_ok=True)
            for name in names:  # fixed filenames; never extract untrusted paths
                (a.out / name).write_bytes(archive.extractfile(name).read())
    print(f"Hourly source copied: {a.out}", flush=True)
    if a.nhf_source:
        a.nhf_archive.parent.mkdir(parents=True, exist_ok=True)
        partial = a.nhf_archive.with_suffix(".partial")
        command = shlex.join([a.remote_python, "-", "--source", a.nhf_source, "--lag-minutes", str(a.lag_minutes)])
        with (ROOT / "src/foundation/nhf.py").open("rb") as code, partial.open("wb") as out:
            subprocess.run([*ssh, command], stdin=code, stdout=out, check=True)
        partial.replace(a.nhf_archive)
        print(f"Causal NHF features copied: {a.nhf_archive}")
    subprocess.run([sys.executable, str(ROOT / "scripts/prepare_data.py"), "--contour", "intraday_hour",
                    "--source", str(a.out), "--out", str(a.out.with_name("panel_hourly_ready"))], check=True)


if __name__ == "__main__":
    main()
