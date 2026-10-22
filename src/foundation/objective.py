"""User-supplied objective, kept outside the evolution engine and candidate code."""
from __future__ import annotations

import hashlib
import importlib.util
import inspect
import math
import os
from pathlib import Path
from numbers import Real


def load_objective(path=None):
    path = Path(path or os.environ.get("ALPHA_OBJECTIVE_FILE", ""))
    if not path.is_file() or path.suffix != ".py":
        raise ValueError("custom objective requires --objective-file FILE.py / evolution.objective_file")
    spec = importlib.util.spec_from_file_location("_user_objective", path)
    module = importlib.util.module_from_spec(spec)
    source = path.read_bytes()
    exec(compile(source, str(path), "exec"), module.__dict__)
    fn = getattr(module, "evaluate", None)
    description = getattr(module, "DESCRIPTION", "")
    if not callable(fn) or not isinstance(description, str) or not description.strip():
        raise ValueError(f"{path}: define evaluate(*, metrics, factor, panel, returns) and nonempty DESCRIPTION")
    try:
        inspect.signature(fn).bind(metrics={}, factor=None, panel=None, returns={})
    except TypeError as exc:
        raise ValueError(f"{path}: evaluate must accept metrics, factor, panel, returns as keywords") from exc
    return fn, description.strip(), hashlib.sha256(source).hexdigest()


def evaluate_objective(fn, **context):
    value = fn(**context)
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
        raise ValueError("custom objective must return one finite number (larger is better)")
    return float(value)


def objective_fingerprint():
    if os.getenv("ALPHA_FITNESS_METRIC") != "custom":
        return None
    _, description, digest = load_objective()
    return {"sha256": digest, "description": description}
