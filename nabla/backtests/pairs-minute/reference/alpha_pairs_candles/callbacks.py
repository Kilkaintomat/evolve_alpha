"""Ordinary Python callbacks; host-owned Optuna, monetary IS and carried OOS.

No alternative evolution engine. The existing Giga worker calls evaluate_source.
Vectorized apply is source-guarded and checked on physically shortened prefixes;
these finite behavioral checks are not a proof against arbitrary Python attacks.
"""
import ast
import copy
from dataclasses import asdict
from types import SimpleNamespace
from types import MappingProxyType

import numpy as np

from .walk_forward import run_walk_forward, pnl_over_dd

COLUMNS = frozenset({"minute", "ratio", "avg_ratio", "std_ratio", "dividend_left", "dividend_right",
    *(leg + "_" + f for leg in ("left", "right") for f in ("open", "high", "low", "close", "volume")),
    "mcftrr", "ruonia", "brent", "usdrub", "left_price", "right_price", "daily_history",
    "index", "date", "columns", "desired_mode"})


def parse_program(source):
    from foundation.ast_guard import validate_strategy_code
    if len(source.encode()) > 120000:
        raise ValueError("candidate exceeds existing module size limit")
    # Unlike daily tune, this callback only proposes parameters. EVERY trial's
    # money is computed by the host, before objective_fn receives its summary.
    validate_strategy_code(source, allowed_columns=COLUMNS)
    tree = ast.parse(source)
    denied = {'open','input','getattr','setattr','delattr','globals','locals','vars','dir',
        'eval','exec','compile','__import__','breakpoint','read_csv','read_parquet','read_pickle',
        'read_json','read_html','read_excel','read_sql','read_table','load','loadtxt','genfromtxt',
        'fromfile','memmap','open_memmap','load_library','ctypeslib','ctypes','CDLL','PyDLL',
        'DataSource','HDFStore','ExcelFile'}
    entry = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "entrypoint"]
    if len(entry) != 1:
        raise ValueError("one entrypoint required")
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module not in {"alpha_pairs_candles.callbacks", "numpy", "pandas", "math"}:
                raise ValueError("callback import outside numerical API")
            if node.module == "alpha_pairs_candles.callbacks" and any(
                    a.name != "run_strategy_on_partition" for a in node.names):
                raise ValueError("only runner may be imported from the host")
            if any(a.name in denied or a.name.startswith('_') for a in node.names):
                raise ValueError("reader/dynamic capability is not a numerical import")
        if isinstance(node, ast.Import) and any(a.name not in {"numpy", "pandas", "math"} for a in node.names):
            raise ValueError("callback import outside numerical API")
        if isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise ValueError("private capabilities are not callback inputs")
        if isinstance(node, ast.Name) and (node.id in denied or node.id.startswith('__')):
            raise ValueError("file/dynamic capability is not a callback input")
        if isinstance(node, ast.Attribute) and (node.attr in denied or
                node.attr.startswith('read_') or (node.attr.startswith('to_') and
                node.attr not in {'to_numpy','to_list','to_numeric','to_datetime','to_timedelta'})):
            raise ValueError("file/dynamic method is outside numerical callbacks")
    return SimpleNamespace(source=source, ast_nodes=sum(1 for _ in ast.walk(tree)))


def run_strategy_on_partition(*, tune_fn, apply_fn, propose_use_fn=None, objective_fn=None, defaults=None,
                              risk_fn=None):
    """Declare callbacks, not data access. tune_fn(trial, IS_frame, IS_macro)."""
    return {"tune": tune_fn, "apply": apply_fn, "use": propose_use_fn,
            "objective": objective_fn, "defaults": dict(defaults or {}), "risk":risk_fn}


def _snapshot(callbacks):
    import cloudpickle
    # Dynamic candidate module is never entered in sys.modules: functions are
    # captured by value, not imported back from a mutated live module.
    payload = cloudpickle.dumps(callbacks)
    return lambda: cloudpickle.loads(payload)


def _risk_decider(declared,params,records,modes):
    """Keep fresh globals/closures on EVERY call, restoring only the risk graph."""
    restore = _snapshot(declared['risk'])
    scalar = {int,float,str,bool,bytes,type(None)}
    simple = type(params) is dict and all(type(k) in scalar and type(v) in scalar
                                        for k,v in params.items())
    def decide(index,position):
        current = {**records[index],'desired_mode':int(modes[index])}
        copied = params.copy() if simple else copy.deepcopy(params)
        return restore()(MappingProxyType(current),position,copied)
    return decide


def evaluate_source(source, days, frames, config, *, actions=(), macros=None, trials=30, seed=42,
                    spread_bps=5, compiled=True):
    parse_program(source)
    namespace = {"__name__": "_candle_candidate"}
    exec(compile(source, "candidate.py", "exec"), namespace)
    declared = namespace["entrypoint"]()
    if set(declared) != {"tune", "apply", "use", "objective", "defaults", "risk"}:
        raise ValueError("entrypoint must return the host callback declaration")
    fresh = _snapshot(declared)
    import pandas as pd
    macro = (pd.DataFrame(index=pd.DatetimeIndex([]),columns=['mcftrr','ruonia','brent','usdrub'],dtype=float)
             if macros is None else macros)

    class Strategy:
        name = "python_callbacks"
        def __init__(self, is_days):
            # Pandas compares attrs when concatenating; preserve the last
            # strictly-past history explicitly, without comparing DataFrames.
            pieces = []
            for d in is_days:
                frame = frames[d.day].copy(deep=True)
                frame.attrs = {}
                pieces.append(frame)
            self.train = pd.concat(pieces)
            self.train.attrs["daily_history"] = frames[is_days[-1].day].attrs.get("daily_history")
            self.macro = macro.loc[:self.train.index[-1]].copy()
            self.defaults = fresh()["defaults"]

        def suggest(self, trial):
            result = fresh()["tune"](trial, self.train.copy(deep=True), self.macro.copy(deep=True))
            if not isinstance(result, dict):
                raise ValueError("tune must return a parameter dict")
            return result

        @staticmethod
        def admissible(params):
            # Candidate may signal a parameter constraint without hiding money errors.
            return params.get("admissible", True) is True

        def apply(self, day, params):
            frame = frames[day.day]
            def call(n):
                cb = fresh()
                view = frame.iloc[:n].copy(deep=True)
                missing_pair = ~np.isfinite(frame['ratio'].to_numpy()[:n])
                available_macro = macro.loc[:view.index[-1]].copy(deep=True)
                if cb["use"] is not None and not cb["use"](copy.deepcopy(params),
                        self.train.copy(deep=True), self.macro.copy(deep=True)):
                    return np.zeros(n, dtype=np.int8)
                value = np.asarray(cb["apply"](view, available_macro, copy.deepcopy(params)))
                if value.shape != (n,) or value.dtype.kind not in "iu" or not np.isin(value, (-2,-1,0,1,2)).all():
                    raise ValueError("apply must return one integer mode -2..2 per completed minute")
                value = value.astype(np.int8, copy=True)
                # Missing paired observation is a host execution restriction,
                # not a reason every candidate must implement the same guard.
                value[missing_pair] = 0
                return value
            full = call(len(frame))
            # Independent fresh state, genuine shortened inputs; never mask future rows.
            for cut in sorted({1, max(1, len(frame)//2), max(1, len(frame)-1)}):
                if not np.array_equal(call(cut), full[:cut]):
                    raise ValueError("apply prefix invariance failed")
            return full

        def risk(self,day,params,modes):
            if declared['risk'] is None:
                return None
            frame = frames[day.day]
            aligned = macro.reindex(frame.index,method='ffill') if len(macro) else None
            # Build scalar records once; never allocate a pandas Series on every
            # risk decision. Only the current record is disclosed to the callback.
            records = frame.to_dict('records')
            if aligned is not None:
                for current,values in zip(records,aligned.to_dict('records'),strict=True):
                    current.update(values)
            return _risk_decider(declared,params,records,modes)

    def objective(result):
        fn = fresh()["objective"]
        if fn is None:
            return pnl_over_dd(result)
        summary = {k: copy.deepcopy(result[k]) for k in (
            "daily", "final_marked_pl", "sampled_drawdown", "peak", "total_commissions")}
        return float(fn(summary))

    result = run_walk_forward(days, None, config, actions=actions, trials=trials, seed=seed,
        spread_bps=spread_bps, compiled=compiled, objective=objective,
        strategy_factory=Strategy, diagnostic=True)
    result["account"] = asdict(result["account"])
    return result
