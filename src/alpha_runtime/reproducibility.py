"""Run provenance and Python/NumPy random state, without changing the search engine."""
from __future__ import annotations

import hashlib
from importlib.metadata import distributions
import json
import os
from pathlib import Path
import platform
import random
import shutil
import sys
import time

def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
    temp.replace(path)


def resources(directory):
    memory = None
    if sys.platform == "linux":
        values = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
        memory = int(values["MemAvailable"].split()[0]) * 1024
        # Container memory can be lower than the host's available RAM.
        for limit, used in (("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory.current"),
                            ("/sys/fs/cgroup/memory/memory.limit_in_bytes", "/sys/fs/cgroup/memory/memory.usage_in_bytes")):
            try:
                cap = int(Path(limit).read_text()) - int(Path(used).read_text())
                memory = min(memory, max(0, cap))
            except (OSError, ValueError):
                pass
    return {"logical_cpus": len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count(),
            "available_memory_bytes": memory, "free_disk_bytes": shutil.disk_usage(directory).free}


def check_resources(directory):
    available = resources(directory)
    if available["free_disk_bytes"] < 512 * 2**20:
        raise ValueError("less than 512 MiB free disk: free space or choose another working directory")
    if available["available_memory_bytes"] is not None and available["available_memory_bytes"] < 256 * 2**20:
        raise ValueError("less than 256 MiB available RAM: free memory; reduce --dags and --parallel")
    return available


def environment(directory):
    return {"python": sys.version, "platform": platform.platform(), "resources": resources(directory),
            "packages": {d.metadata["Name"]: d.version for d in distributions() if d.metadata["Name"]},
            "random_seed": int(os.getenv("ALPHA_RANDOM_SEED", "42")),
            "python_hash_seed": os.getenv("PYTHONHASHSEED"),
            "deterministic_replay": False,
            "limitations": "LLM replies, async scheduling, UUIDs and library-specific generators are not fixed by the seed"}


def initialize_random(seed, path=None, *, resume=False):
    import numpy as np
    random.seed(seed)
    np.random.seed(seed)
    if not resume or not path or not Path(path).exists():
        return "seed"
    data = json.loads(Path(path).read_text())
    if data["seed"] != seed:
        raise ValueError("random seed differs from the saved state")
    def tuples(value):
        return tuple(tuples(v) for v in value) if isinstance(value, list) else value
    random.setstate(tuples(data["python"]))
    state = data["numpy"]
    np.random.set_state((state[0], np.array(state[1], dtype=np.uint32), *state[2:]))
    return "saved state"


def save_random(seed, path):
    import numpy as np
    state = np.random.get_state()
    write_json(path, {"seed": seed, "python": random.getstate(),
                      "numpy": [state[0], state[1].tolist(), *state[2:]], "saved_at": time.time()})


def checkpoint_record(runtime, experiment):
    runtime, experiment = Path(runtime), Path(experiment)
    snapshots = list(runtime.glob("*.rdb"))
    if len(snapshots) != 1 or snapshots[0].stat().st_size == 0:
        raise ValueError("checkpoint missing or ambiguous; Redis must remain running")
    path = snapshots[0]
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    write_json(experiment / "checkpoint.json", {
        "saved_at": time.time(), "rdb": str(path), "bytes": path.stat().st_size, "sha256": digest,
        "random_state": str(runtime / "random_state.json"),
        "restore": "same checkout + panel + initial seeds + run config + grid.json + .redis_runtime_<name>; use --resume",
    })
