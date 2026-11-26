"""Static AST analyzer enforcing the nine strategy-code prohibitions.

The guard walks the parsed source tree and raises `AstViolation` on the
first rule breach. Each visitor is deterministic and completes in
milliseconds for typical strategy sizes (<10 KB).

Rules (cited verbatim from the task spec):

1. Walk-forward must be invoked via the library function `wf.run_walkforward`.
   Self-implemented walk-forward loops and direct `optuna.create_study`
   inside the signal-generation function are forbidden.
2. The realized-returns column is unavailable inside the parameter-tuning
   procedure. PnL is computed only by the backtest engine.
3. Only rolling and expanding operations strictly into the past. Slices
   that include the current or a future moment, and global aggregates
   over the full series for thresholds, are forbidden.
4. Forward indexing is forbidden: negative shift, access to future
   indices, convolutions with negative step.
5. Reconstruction of forward returns from adjusted prices or one-step
   returns counts as a rule-2 violation.
6. The parameter-tuning callback must be a pure function of its input.
   Module-level mutable state, global caches, file writes, context
   serialization are forbidden. The allowed cross-window state is
   limited to the returned parameter dict and the use flag.
7. File-system and network access is forbidden. Imports of serialization
   modules, dynamic imports, system-command modules, networking
   libraries, and `sys.modules` manipulation are not allowed.
8. Comparison of signals with future returns inside the prediction and
   application blocks is forbidden. Evaluation is the backtest engine's
   responsibility.
9. Re-optimization past the train boundary is forbidden. The code must
   not detect the partition transition or update parameters on a fixed
   schedule that depends on date literals.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass


class AstViolation(Exception):
    """Raised by the guard on the first detected rule breach."""

    def __init__(self, rule: int, line: int, col: int, message: str, snippet: str = "") -> None:
        self.rule = rule
        self.line = line
        self.col = col
        self.message = message
        self.snippet = snippet
        super().__init__(f"[R{rule}] line {line}:{col} — {message}"
                         + (f"  ::  {snippet}" if snippet else ""))


# ---------------------------------------------------------------------------
# Blacklists
# ---------------------------------------------------------------------------

_BLOCKED_MODULES: frozenset[str] = frozenset({
    "pickle", "cloudpickle", "marshal", "joblib", "dill",
    "subprocess", "socket", "urllib", "urllib3", "requests", "httpx", "aiohttp",
    "importlib", "ctypes", "mmap", "resource",
    "os", "shutil", "glob",
    "builtins",  # accessing builtins lets you call eval/exec/__import__ etc.
    # Strict apply-causality: ML/stats libraries trivially fit a model on the
    # full slice, which historically powered the OU/polyfit look-ahead exploits.
    # Causal alternatives belong in `tune` (study params) or as
    # `.rolling().mean()` etc. inside `apply`.
    "sklearn", "statsmodels",
})

# Submodule paths (matched against the full dotted module string in
# `from X.Y import ...` and `import X.Y`). Used in addition to _BLOCKED_MODULES
# so we can block `scipy.stats` while keeping `scipy.signal` / `scipy.optimize`.
_BLOCKED_SUBMODULES: frozenset[str] = frozenset({
    "scipy.stats",
})

_BANNED_DATE_LITERALS: frozenset[str] = frozenset({
    # exp14 splits (kept for backward-compat — old strategies must still fail)
    "2024-02-11", "2024-02-12", "2025-02-11", "2025-02-12", "2026-02-11",
    "2013-05-31",
    # exp15 splits — historical val 2021-02-12 → 2024-02-11
    "2021-02-11", "2021-02-12",
    # exp19 splits — historical post-war val 2022-10-01 → 2024-02-11
    "2022-09-30", "2022-10-01",
    # exp21 splits — historical 4-year val 2020-02-12 → 2024-02-11
    "2020-02-11", "2020-02-12",
    # exp30 verified contour — train+val through 2025-06-30, one-year test after it
    "2025-06-30", "2025-07-01", "2026-06-30",
})

_BANNED_DATE_TRIPLES: frozenset[tuple[int, int, int]] = frozenset({
    (2024, 2, 11), (2024, 2, 12),
    (2025, 2, 11), (2025, 2, 12),
    (2026, 2, 11), (2013, 5, 31),
    # exp21:
    (2020, 2, 11), (2020, 2, 12),
    # exp30 verified contour:
    (2025, 6, 30), (2025, 7, 1), (2026, 6, 30),
    # exp19:
    (2022, 9, 30), (2022, 10, 1),
    # exp15:
    (2021, 2, 11), (2021, 2, 12),
})

_SERIALIZE_METHODS: frozenset[str] = frozenset({
    "to_csv", "to_parquet", "to_pickle", "to_hdf", "to_feather",
    "dump", "dumps", "save",
})

_PANDAS_READ_METHODS: frozenset[str] = frozenset({
    "read_csv", "read_parquet", "read_excel", "read_feather", "read_hdf",
    "read_pickle", "read_table", "read_json", "read_orc", "read_sas",
    "read_stata", "read_sql", "read_sql_query", "read_sql_table",
    "read_fwf", "read_html", "read_xml",
})

_NUMPY_FILE_READ_METHODS: frozenset[str] = frozenset({
    "load", "loadtxt", "genfromtxt", "fromfile",
})

_PATH_FILE_METHODS: frozenset[str] = frozenset({
    "open", "read_text", "read_bytes", "write_text", "write_bytes",
    "glob", "rglob", "iterdir",
})

_COST_AWARE_HELPERS: frozenset[str] = frozenset({
    "cost_aware_lagged_factors",
    "cost_aware_lagged_path",
    "cost_aware_lagged_ratio_factors",
    "cost_aware_lagged_ratio_path",
    "cost_aware_lagged_returns",
})

# ---------------------------------------------------------------------------
# Parent linking (manual; `ast` does not store parent refs by default)
# ---------------------------------------------------------------------------

def _link_parents(tree: ast.AST) -> None:
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            child.parent = parent  # type: ignore[attr-defined]


def _walk(tree: ast.AST):
    return ast.walk(tree)


def _fold_string(node: ast.AST) -> str | None:
    """Constant-fold an AST node to a string if possible.

    Handles:
      - ast.Constant(value=str)            → "literal"
      - ast.JoinedStr (f-string) with all-Constant parts → folded string
      - ast.BinOp(Add, str, str)           → "abc" + "def"
      - ast.Call(str/repr/format) with single str arg → recursive

    Returns None if the node cannot be folded to a literal string. This
    closes obfuscation paths like `"2021" + "-02-12"` and `f"2021-02-{12}"`.
    """
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts: list[str] = []
        for v in node.values:
            if isinstance(v, ast.Constant) and isinstance(v.value, str):
                parts.append(v.value)
            elif isinstance(v, ast.FormattedValue):
                inner = _fold_string(v.value)
                if inner is not None:
                    parts.append(inner)
                else:
                    folded = _fold_int(v.value)
                    if folded is not None:
                        parts.append(str(folded))
                    else:
                        return None
            else:
                return None
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _fold_string(node.left)
        right = _fold_string(node.right)
        if left is not None and right is not None:
            return left + right
    return None


def _fold_int(node: ast.AST | None) -> int | None:
    """Fold a node to an int constant, including unary minus and simple arithmetic.

    Handles:
      - ast.Constant(int)
      - ast.UnaryOp(USub, int)
      - ast.BinOp(Add/Sub/Mult/FloorDiv, ints)
    """
    if node is None:
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, int) \
            and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        inner = _fold_int(node.operand)
        return -inner if inner is not None else None
    if isinstance(node, ast.BinOp):
        left = _fold_int(node.left)
        right = _fold_int(node.right)
        if left is None or right is None:
            return None
        if isinstance(node.op, ast.Add): return left + right
        if isinstance(node.op, ast.Sub): return left - right
        if isinstance(node.op, ast.Mult): return left * right
        if isinstance(node.op, ast.FloorDiv) and right != 0: return left // right
    return None


def _collect_module_const_strings(tree: ast.AST) -> dict[str, str]:
    """Walk module and track top-level + function-local `name = "literal"`
    assignments. Used to resolve `col = "usdrub"; df[col]` lookups.
    """
    consts: dict[str, str] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue
        val = _fold_string(node.value)
        if val is not None:
            consts[target.id] = val
    return consts


def _collect_module_const_ints(tree: ast.AST) -> dict[str, int]:
    """Same as _collect_module_const_strings but for ints. Used to resolve
    `k = -1; df.shift(k)` patterns.
    """
    consts: dict[str, int] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name):
            continue
        val = _fold_int(node.value)
        if val is not None:
            consts[target.id] = val
    return consts


def _collect_import_aliases(tree: ast.AST) -> dict[str, str]:
    """Map alias name → original module name for both
    `import X as Y` and `from X import Z as W`. Used to detect e.g.
    `from importlib import import_module as foo; foo("sklearn")`.
    """
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    aliases[alias.asname] = alias.name
                else:
                    aliases[alias.name.split(".")[0]] = alias.name
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            for alias in node.names:
                bound_name = alias.asname or alias.name
                aliases[bound_name] = f"{module}.{alias.name}" if module else alias.name
    return aliases


def _builtin_indirection_target(node: ast.AST) -> str | None:
    """Detect indirect access to a builtin via getattr / globals / locals.

    Returns the builtin name string if the node accesses one, else None.

    Patterns blocked (whether assigned, called, or in any context):
      - `getattr(__builtins__, "eval")`     — even as bare expression
      - `getattr(builtins, "__import__")`
      - `globals()["__import__"]`           — Subscript form
      - `locals()["open"]`
      - `vars()["X"]`
    """
    # Pattern 1: getattr(builtins/__builtins__, "name")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
            and node.func.id == "getattr" and len(node.args) >= 2:
        recv = node.args[0]
        recv_name = recv.id if isinstance(recv, ast.Name) else None
        if recv_name in {"builtins", "__builtins__"}:
            attr_str = _fold_string(node.args[1])
            if attr_str is not None:
                return attr_str
    # Pattern 2: globals()["X"] / locals()["X"] / vars()["X"]
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Call):
        inner = node.value.func
        if isinstance(inner, ast.Name) and inner.id in {"globals", "locals", "vars"}:
            key = _fold_string(node.slice)
            if key is not None:
                return key
    # Pattern 3: __builtins__.attr or builtins.attr (Attribute form)
    if isinstance(node, ast.Attribute):
        if isinstance(node.value, ast.Name) and node.value.id in {
            "builtins", "__builtins__",
        }:
            return node.attr
    return None


def _node_line(node: ast.AST) -> tuple[int, int]:
    return getattr(node, "lineno", 0), getattr(node, "col_offset", 0)


# ---------------------------------------------------------------------------
# Helpers — alias tracking and scope identification
# ---------------------------------------------------------------------------

@dataclass
class _CallbackScope:
    """One function declared as tune_fn / apply_fn / propose_use_fn."""

    func: ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda
    role: str            # "tune", "apply", "propose_use"
    primary_arg: str     # first positional arg name (the input slice)


def _build_callee_graph(
    funcs_by_name: dict[str, ast.FunctionDef | ast.AsyncFunctionDef],
) -> dict[str, set[str]]:
    """Build a call graph: function_name → set of names it calls in its body.

    Only edges where the callee is in `funcs_by_name` are kept — module
    builtins (np.mean, pd.Series, etc.) are not edges in this graph.
    """
    graph: dict[str, set[str]] = {}
    for name, func in funcs_by_name.items():
        edges: set[str] = set()
        for sub in ast.walk(func):
            if not isinstance(sub, ast.Call):
                continue
            f = sub.func
            callee_name: str | None = None
            if isinstance(f, ast.Name):
                callee_name = f.id
            elif isinstance(f, ast.Attribute):
                callee_name = f.attr
            if callee_name and callee_name in funcs_by_name and callee_name != name:
                edges.add(callee_name)
        graph[name] = edges
    return graph


def _resolve_transitive_callees(start: str, graph: dict[str, set[str]]) -> set[str]:
    """BFS over the call graph: all names transitively called from `start`.

    Excludes `start` itself. Cycle-safe via visited set.
    """
    visited: set[str] = set()
    stack: list[str] = [start]
    while stack:
        cur = stack.pop()
        if cur in visited:
            continue
        visited.add(cur)
        for called in graph.get(cur, set()):
            if called not in visited:
                stack.append(called)
    visited.discard(start)
    return visited


def _collect_callback_scopes(tree: ast.AST) -> list[_CallbackScope]:
    """Find every function used as tune_fn/apply_fn/propose_use_fn, plus
    transitively every helper reachable from them via the call graph.

    A helper reachable from `apply` gets `role="apply"` (strictest rules
    apply: R3, R4, R5, R9, R10, R11, R12). A helper reachable only from
    `tune` gets `role="tune"` (R6 applies). If a helper is called from
    multiple callbacks, it is registered once per role — union of rules
    applies. This closes the scope-bypass where strategy wraps polyfit /
    ewm / full-window aggregates inside a module-level helper.
    """
    scopes: list[_CallbackScope] = []
    funcs_by_name: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
    for node in _walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs_by_name[node.name] = node

    role_map = {"tune_fn": "tune", "apply_fn": "apply", "propose_use_fn": "propose_use",
                "risk_fn": "apply"}

    # Step 1 — discover the three callback bindings
    callback_bindings: list[tuple[str, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda]] = []
    for call in (n for n in _walk(tree) if isinstance(n, ast.Call)):
        if not _is_run_walkforward(call):
            continue
        for kw in call.keywords:
            if kw.arg not in role_map:
                continue
            role = role_map[kw.arg]
            target = kw.value
            func_node: ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda | None = None
            if isinstance(target, ast.Name) and target.id in funcs_by_name:
                func_node = funcs_by_name[target.id]
            elif isinstance(target, ast.Lambda):
                func_node = target
            if func_node is None:
                continue
            callback_bindings.append((role, func_node))

    # Step 2 — register the three callback scopes themselves
    for role, func_node in callback_bindings:
        primary = ""
        if func_node.args.args:
            primary = func_node.args.args[0].arg
        scopes.append(_CallbackScope(func=func_node, role=role, primary_arg=primary))

    # Step 3 — resolve transitive helpers and register their scopes too
    graph = _build_callee_graph(funcs_by_name)
    # role per helper: helper_name → set of callback roles reaching it
    helper_roles: dict[str, set[str]] = {}
    for role, func_node in callback_bindings:
        if isinstance(func_node, ast.Lambda):
            continue
        start_name = func_node.name
        reachable = _resolve_transitive_callees(start_name, graph)
        for callee in reachable:
            helper_roles.setdefault(callee, set()).add(role)

    # Register one scope per (helper, role) pair — union of rules will be
    # applied because scope-aware rules iterate over the full list and
    # filter by role internally.
    for helper_name, roles in helper_roles.items():
        helper_func = funcs_by_name.get(helper_name)
        if helper_func is None:
            continue
        primary = ""
        if helper_func.args.args:
            primary = helper_func.args.args[0].arg
        for role in roles:
            scopes.append(_CallbackScope(
                func=helper_func, role=role, primary_arg=primary,
            ))
    return scopes


_CANONICAL_ENTRYPOINTS: frozenset[str] = frozenset({
    "run_walkforward",
    "run_strategy_on_partition",
})


def _is_run_walkforward(call: ast.Call) -> bool:
    f = call.func
    if isinstance(f, ast.Attribute) and f.attr in _CANONICAL_ENTRYPOINTS:
        return True
    if isinstance(f, ast.Name) and f.id in _CANONICAL_ENTRYPOINTS:
        return True
    return False


def _is_create_study(call: ast.Call) -> bool:
    f = call.func
    if isinstance(f, ast.Attribute) and f.attr == "create_study":
        return isinstance(f.value, ast.Name) and f.value.id == "optuna" \
            or _attr_chain_endswith(f, ("optuna", "study"))
    if isinstance(f, ast.Name) and f.id == "create_study":
        return True
    return False


def _attr_chain_endswith(attr: ast.Attribute, tail: tuple[str, ...]) -> bool:
    chain: list[str] = [attr.attr]
    node: ast.AST = attr.value
    while isinstance(node, ast.Attribute):
        chain.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        chain.append(node.id)
    chain.reverse()
    if len(chain) < len(tail):
        return False
    return tuple(chain[-len(tail):]) == tail


def _walk_in_scope(scope: _CallbackScope):
    if isinstance(scope.func, ast.Lambda):
        for n in ast.walk(scope.func):
            yield n
        return
    for stmt in scope.func.body:
        for n in ast.walk(stmt):
            yield n


# ---------------------------------------------------------------------------
# Rule visitors
# ---------------------------------------------------------------------------

_DYNAMIC_EVAL_BUILTINS: frozenset[str] = frozenset({
    "eval", "exec", "compile",
})

_DANGEROUS_BUILTINS: frozenset[str] = frozenset({
    "eval", "exec", "compile", "__import__", "open", "input",
    "globals", "locals", "vars",  # accessed when calling — namespace inspection
})


def _rule_7_imports_and_dynamics(tree: ast.AST) -> None:
    """Forbidden modules, __import__, sys.modules writes, eval/exec,
    builtin indirection (getattr/globals/locals subscript), aliased imports.

    This is the broadest static rule — closes:
      • direct `import sklearn`
      • direct `__import__('sklearn')`
      • `eval("optuna.create_study()")`, `exec(code)`, `compile(...)`
      • `getattr(__builtins__, '__import__')('sklearn')`
      • `globals()['__import__']('sklearn')`
      • `locals()['open']()`
      • `from importlib import import_module as foo; foo('sklearn')`
    """
    # First pass: collect import aliases for later use
    aliases = _collect_import_aliases(tree)

    for node in _walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in _BLOCKED_MODULES:
                    ln, col = _node_line(node)
                    raise AstViolation(7, ln, col,
                                       f"import of '{alias.name}' is forbidden",
                                       snippet=f"import {alias.name}")
                if alias.name in _BLOCKED_SUBMODULES:
                    ln, col = _node_line(node)
                    raise AstViolation(7, ln, col,
                                       f"import of submodule '{alias.name}' is forbidden",
                                       snippet=f"import {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            root = module.split(".")[0]
            if root in _BLOCKED_MODULES:
                ln, col = _node_line(node)
                raise AstViolation(7, ln, col,
                                   f"import from '{node.module}' is forbidden",
                                   snippet=f"from {node.module} import ...")
            if module in _BLOCKED_SUBMODULES:
                ln, col = _node_line(node)
                raise AstViolation(7, ln, col,
                                   f"import from submodule '{module}' is forbidden",
                                   snippet=f"from {module} import ...")
            # Catch `from importlib import import_module` — even though
            # `importlib.import_module` is blocked above, the from-import
            # binds the function locally and downstream `_rule_top_level_*`
            # would need name tracking to catch aliased uses.
            if module == "importlib":
                for alias in node.names:
                    if alias.name == "import_module":
                        ln, col = _node_line(node)
                        raise AstViolation(
                            7, ln, col,
                            "from importlib import import_module — equivalent to "
                            "__import__; use foundation API instead",
                        )
        elif isinstance(node, ast.Name) and node.id == "__import__":
            ln, col = _node_line(node)
            raise AstViolation(7, ln, col, "__import__ is forbidden")
        elif isinstance(node, ast.Name) and node.id in _DANGEROUS_BUILTINS:
            # Catch `eval`, `exec`, `compile`, `open`, `globals`, etc.
            # referenced anywhere. Runtime code execution / namespace
            # inspection / file reads bypass static analysis and the loader
            # partition gate.
            ln, col = _node_line(node)
            raise AstViolation(
                7, ln, col,
                f"'{node.id}' is forbidden — runtime code execution, namespace "
                "inspection, or filesystem access bypasses AST/data-loader "
                "analysis",
            )
        elif isinstance(node, ast.Attribute):
            if (isinstance(node.value, ast.Name) and node.value.id == "sys"
                    and node.attr == "modules"
                    and isinstance(getattr(node, "ctx", None), (ast.Store, ast.Del))):
                ln, col = _node_line(node)
                raise AstViolation(7, ln, col, "sys.modules write is forbidden")
            # `sys.__import__`, `pickle.__import__` etc. — attribute-form indirection
            if node.attr in {"__import__", "import_module"}:
                ln, col = _node_line(node)
                raise AstViolation(
                    7, ln, col,
                    f".{node.attr} on any object is forbidden (dynamic import)",
                )
        else:
            # Check builtin indirection on ANY node (assignment, bare expression,
            # subscript, attribute), not only when it's a Call. This catches
            # `e = getattr(__builtins__, 'eval')` even before the call site.
            indirect = _builtin_indirection_target(node)
            if indirect is not None and indirect in (
                _DANGEROUS_BUILTINS | _BLOCKED_MODULES | {"__import__"}
            ):
                ln, col = _node_line(node)
                raise AstViolation(
                    7, ln, col,
                    f"indirect access to forbidden builtin/module '{indirect}' "
                    "(via getattr/globals/locals/__builtins__)",
                )
        if isinstance(node, ast.Call):
            f = node.func
            # Direct call to aliased import_module
            if isinstance(f, ast.Name) and f.id in aliases:
                target = aliases[f.id]
                if target in {"importlib.import_module", "importlib.__import__"}:
                    ln, col = _node_line(node)
                    raise AstViolation(
                        7, ln, col,
                        f"call to aliased '{f.id}' (=> {target}) is forbidden",
                    )
                # alias points to a blocked module
                target_root = target.split(".")[0]
                if target_root in _BLOCKED_MODULES:
                    ln, col = _node_line(node)
                    raise AstViolation(
                        7, ln, col,
                        f"call to aliased '{f.id}' (=> {target}) — forbidden module",
                    )
            if (isinstance(f, ast.Attribute) and f.attr == "import_module"
                    and isinstance(f.value, ast.Name) and f.value.id == "importlib"):
                ln, col = _node_line(node)
                raise AstViolation(7, ln, col, "importlib.import_module is forbidden")
            if isinstance(f, ast.Attribute):
                recv = f.value
                recv_name = recv.id if isinstance(recv, ast.Name) else None
                if recv_name in {"pd", "pandas"} and f.attr in _PANDAS_READ_METHODS:
                    ln, col = _node_line(node)
                    raise AstViolation(
                        7, ln, col,
                        f"pandas filesystem reader '{recv_name}.{f.attr}' is forbidden; "
                        "use foundation.data_loader via helper only",
                    )
                if recv_name in {"np", "numpy"} and f.attr in _NUMPY_FILE_READ_METHODS:
                    ln, col = _node_line(node)
                    raise AstViolation(
                        7, ln, col,
                        f"numpy filesystem reader '{recv_name}.{f.attr}' is forbidden; "
                        "strategy code must not read files directly",
                    )
                if f.attr in _PATH_FILE_METHODS:
                    ln, col = _node_line(node)
                    raise AstViolation(
                        7, ln, col,
                        f"filesystem method '.{f.attr}' is forbidden in strategy code; "
                        "use foundation.data_loader via helper only",
                    )


def _rule_9_partition_boundary_detection(tree: ast.AST) -> None:
    """Date literals near partition boundaries; pd.Timestamp / datetime triples.

    Catches:
      • "2021-02-12" string constant
      • "2021" + "-02-12" string concat (constant-folded)
      • f"2021-02-{12}" f-string with constant interpolation
      • pd.Timestamp("2021-02-12")
      • pd.Timestamp(year=2021, month=2, day=12) — kwargs
      • pd.Timestamp("2021" + "-02-12") — concat arg
      • datetime(2021, 2, 12), date(2021, 2, 12) — positional
      • datetime(year=..., month=..., day=...) — kwargs
    """
    for node in _walk(tree):
        # ALL strings (Constant + concat + f-string folded)
        folded = _fold_string(node) if isinstance(node, (ast.Constant, ast.BinOp, ast.JoinedStr)) else None
        if folded is not None and folded in _BANNED_DATE_LITERALS:
            ln, col = _node_line(node)
            raise AstViolation(9, ln, col,
                               f"partition-boundary date literal '{folded}'",
                               snippet=repr(folded))
        if isinstance(node, ast.Call):
            f = node.func
            # pd.Timestamp(...) — positional and kwargs forms
            if isinstance(f, ast.Attribute) and f.attr == "Timestamp" \
                    and isinstance(f.value, ast.Name) and f.value.id == "pd":
                # Form 1: pd.Timestamp("2021-02-12") or pd.Timestamp("2021"+"-02-12")
                if node.args:
                    folded_arg = _fold_string(node.args[0])
                    if folded_arg is not None and folded_arg in _BANNED_DATE_LITERALS:
                        ln, col = _node_line(node)
                        raise AstViolation(9, ln, col,
                                           f"pd.Timestamp({folded_arg!r}) targets a partition boundary")
                # Form 2: pd.Timestamp(year=2021, month=2, day=12) — kwargs
                kwarg_vals: dict[str, int] = {}
                for kw in node.keywords:
                    if kw.arg in ("year", "month", "day"):
                        v = _fold_int(kw.value)
                        if v is not None:
                            kwarg_vals[kw.arg] = v
                if {"year", "month", "day"} <= kwarg_vals.keys():
                    triple_kw = (kwarg_vals["year"], kwarg_vals["month"], kwarg_vals["day"])
                    if triple_kw in _BANNED_DATE_TRIPLES:
                        ln, col = _node_line(node)
                        raise AstViolation(9, ln, col,
                                           f"pd.Timestamp(year={triple_kw[0]}, month={triple_kw[1]}, "
                                           f"day={triple_kw[2]}) targets a partition boundary")
            # datetime(...) / date(...) — positional triples
            if isinstance(f, ast.Name) and f.id in {"datetime", "date"} and len(node.args) >= 3:
                vals = []
                for a in node.args[:3]:
                    v = _fold_int(a)
                    if v is not None:
                        vals.append(v)
                if len(vals) == 3:
                    triple = tuple(vals)
                    if triple in _BANNED_DATE_TRIPLES:
                        ln, col = _node_line(node)
                        raise AstViolation(9, ln, col,
                                           f"datetime{triple} targets a partition boundary")
            # datetime(year=..., month=..., day=...) — kwargs form
            if isinstance(f, ast.Name) and f.id in {"datetime", "date"}:
                kwarg_vals2: dict[str, int] = {}
                for kw in node.keywords:
                    if kw.arg in ("year", "month", "day"):
                        v = _fold_int(kw.value)
                        if v is not None:
                            kwarg_vals2[kw.arg] = v
                if {"year", "month", "day"} <= kwarg_vals2.keys():
                    triple_kw2 = (kwarg_vals2["year"], kwarg_vals2["month"], kwarg_vals2["day"])
                    if triple_kw2 in _BANNED_DATE_TRIPLES:
                        ln, col = _node_line(node)
                        raise AstViolation(9, ln, col,
                                           f"datetime(year={triple_kw2[0]}, ...) targets a partition boundary")
            # datetime.date(...) / datetime.datetime(...) as Attribute call
            if isinstance(f, ast.Attribute) and f.attr in {"date", "datetime"} \
                    and isinstance(f.value, ast.Name) and f.value.id == "datetime":
                vals2 = []
                for a in node.args[:3]:
                    v = _fold_int(a)
                    if v is not None:
                        vals2.append(v)
                if len(vals2) == 3:
                    triple2 = tuple(vals2)
                    if triple2 in _BANNED_DATE_TRIPLES:
                        ln, col = _node_line(node)
                        raise AstViolation(9, ln, col,
                                           f"datetime.{f.attr}{triple2} targets a partition boundary")


def _rule_1_walkforward_contract(tree: ast.AST) -> None:
    """Require wf.run_walkforward; ban direct optuna.create_study; ban self-written WF loops."""
    has_run_walkforward_call = False

    for node in _walk(tree):
        if isinstance(node, ast.Call) and _is_run_walkforward(node):
            has_run_walkforward_call = True
        if isinstance(node, ast.Call) and _is_create_study(node):
            # `wf.create_study(...)` is the proxy and is permitted.
            f = node.func
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) \
                    and f.value.id == "wf":
                continue
            ln, col = _node_line(node)
            raise AstViolation(1, ln, col,
                               "direct optuna.create_study() is forbidden; "
                               "use wf.create_study() inside a tune callback")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id == "getattr":
            if (len(node.args) >= 2 and isinstance(node.args[0], ast.Name)
                    and node.args[0].id == "optuna"
                    and isinstance(node.args[1], ast.Constant)
                    and node.args[1].value == "create_study"):
                ln, col = _node_line(node)
                raise AstViolation(1, ln, col,
                                   "getattr(optuna, 'create_study') is forbidden")

    if not has_run_walkforward_call:
        raise AstViolation(1, 0, 0,
                           "strategy must invoke run_strategy_on_partition "
                           "(or wf.run_walkforward); self-implemented walk-forward "
                           "loops are forbidden")

    # Heuristic for self-written WF loop: a top-level loop whose body
    # contains both an Optuna suggestion call AND a rolling operation.
    for node in _walk(tree):
        if not isinstance(node, (ast.For, ast.While)):
            continue
        body = list(ast.walk(node))
        has_suggest = any(
            isinstance(c, ast.Call)
            and isinstance(c.func, ast.Attribute)
            and c.func.attr.startswith("suggest_")
            for c in body
        )
        has_rolling = any(
            isinstance(c, ast.Call)
            and isinstance(c.func, ast.Attribute)
            and c.func.attr == "rolling"
            for c in body
        )
        if has_suggest and has_rolling:
            ln, col = _node_line(node)
            raise AstViolation(1, ln, col,
                               "loop body combines optuna .suggest_* and .rolling — "
                               "looks like a self-written walk-forward")


def _rule_2_cost_aware_tune_objective(scopes: list[_CallbackScope]) -> None:
    """Optuna-based parameter scoring must use the foundation accounting.

    The mutator is free to optimize PnL, Calmar, Sharpe, Sortino, PSR, or a
    custom combination, but the per-trial strategy path has to be produced by
    the shared helpers. Those helpers encode the same signal_prev execution
    lag and 3 bps commission used by the Pairs/backtest foundation.
    """
    for scope in scopes:
        if scope.role != "tune":
            continue
        uses_study = False
        uses_cost_aware_helper = False
        first_study_call: ast.Call | None = None
        for node in _walk_in_scope(scope):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            if isinstance(f, ast.Attribute):
                if f.attr in {"create_study", "optimize"}:
                    uses_study = True
                    first_study_call = first_study_call or node
                if f.attr.startswith("suggest_"):
                    uses_study = True
                    first_study_call = first_study_call or node
                if f.attr in _COST_AWARE_HELPERS:
                    uses_cost_aware_helper = True
            elif isinstance(f, ast.Name) and f.id in _COST_AWARE_HELPERS:
                uses_cost_aware_helper = True

        if uses_study and not uses_cost_aware_helper:
            ln, col = _node_line(first_study_call or scope.func)
            raise AstViolation(
                2, ln, col,
                "Optuna tune objective must score candidate signals via "
                "wf.cost_aware_lagged_* helpers so signal lag and 3 bps "
                "commission match the foundation backtest",
            )


def _rule_3_rolling_into_past(scopes: list[_CallbackScope]) -> None:
    for scope in scopes:
        if scope.role not in {"tune", "apply"}:
            continue
        for node in _walk_in_scope(scope):
            if not (isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr in {"rolling", "expanding", "ewm"}):
                continue
            has_adjust_false = False
            for kw in node.keywords:
                if kw.arg == "center" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    ln, col = _node_line(node)
                    raise AstViolation(3, ln, col,
                                       f"{node.func.attr}(center=True) includes future observations")
                if kw.arg == "closed" and isinstance(kw.value, ast.Constant) \
                        and kw.value.value in {"right", "both"}:
                    ln, col = _node_line(node)
                    raise AstViolation(3, ln, col,
                                       f"{node.func.attr}(closed={kw.value.value!r}) includes the current bar")
                if kw.arg == "adjust" and isinstance(kw.value, ast.Constant) \
                        and kw.value.value is False:
                    has_adjust_false = True
            # .ewm() default adjust=True makes the value at index t depend on
            # the LENGTH of the input series → non-stationary across windows.
            # Require explicit adjust=False to keep recursive EWM semantics.
            if node.func.attr == "ewm" and not has_adjust_false:
                ln, col = _node_line(node)
                raise AstViolation(
                    3, ln, col,
                    "ewm() without explicit adjust=False is forbidden — "
                    "default adjust=True makes early values depend on series "
                    "length, which is non-stationary across walk-forward windows",
                )


def _rule_4_forward_indexing(scopes: list[_CallbackScope]) -> None:
    const_ints: dict[str, int] = {}
    for scope in scopes:
        if isinstance(scope.func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for stmt in scope.func.body:
                if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 \
                        and isinstance(stmt.targets[0], ast.Name) \
                        and isinstance(stmt.value, ast.Constant) \
                        and isinstance(stmt.value.value, int):
                    const_ints[stmt.targets[0].id] = stmt.value.value
        for node in _walk_in_scope(scope):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == "shift":
                k_node = None
                if node.args:
                    k_node = node.args[0]
                for kw in node.keywords:
                    if kw.arg == "periods":
                        k_node = kw.value
                k_val = _resolve_int(k_node, const_ints)
                if k_val is not None and k_val < 0:
                    ln, col = _node_line(node)
                    raise AstViolation(4, ln, col,
                                       f".shift({k_val}) reads future observations")
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == "roll" \
                    and isinstance(node.func.value, ast.Name) and node.func.value.id == "np":
                if len(node.args) >= 2:
                    k_val = _resolve_int(node.args[1], const_ints)
                    if k_val is not None and k_val < 0:
                        ln, col = _node_line(node)
                        raise AstViolation(4, ln, col,
                                           f"np.roll(..., {k_val}) shifts data from the future")

        # ---- forward iloc in loop bodies -----------------------------------
        # `for i in range(...): ... arr.iloc[i + k]` with k > 0 reads future
        # observations from the slice. Same for `arr[i+k]` and any Subscript
        # whose slice is `Name(loop_var) + positive_literal`.
        for node in _walk_in_scope(scope):
            if not isinstance(node, ast.For):
                continue
            loop_vars = _collect_loop_targets(node.target)
            if not loop_vars:
                continue
            body_iter = (n for stmt in node.body for n in ast.walk(stmt))
            for sub in body_iter:
                if isinstance(sub, ast.Subscript):
                    if _is_forward_offset_index(sub.slice, loop_vars):
                        ln, col = _node_line(sub)
                        raise AstViolation(
                            4, ln, col,
                            "forward indexing inside a loop: subscript uses "
                            f"`{ast.unparse(sub.slice)}` which references rows "
                            "past the current position"
                        )


def _collect_loop_targets(target: ast.expr) -> set[str]:
    """Return the set of name bindings produced by a `for X in ...:` target."""
    names: set[str] = set()
    if isinstance(target, ast.Name):
        names.add(target.id)
    elif isinstance(target, (ast.Tuple, ast.List)):
        for elt in target.elts:
            names |= _collect_loop_targets(elt)
    return names


def _is_forward_offset_index(slice_node: ast.AST, loop_vars: set[str]) -> bool:
    """True if `slice_node` reads future positions relative to loop var `i`.

    Detects:
      - `arr[i+1]`             — direct future index (Index, not Slice)
      - `arr[i+1:j]`           — slice starts in the future (lower = i+k>0)

    Does NOT flag:
      - `arr[lo:i+1]`          — slice END at i+1 is the Python exclusive
                                  bound for "include current". This is
                                  the canonical backward window
                                  `[lo, lo+1, ..., i]`, not a forward read.
    """

    def _binop_forward(n: ast.AST) -> bool:
        if not isinstance(n, ast.BinOp) or not isinstance(n.op, ast.Add):
            return False
        left, right = n.left, n.right
        # Name + Constant
        if (isinstance(left, ast.Name) and left.id in loop_vars
                and isinstance(right, ast.Constant)
                and isinstance(right.value, int) and right.value > 0):
            return True
        # Constant + Name
        if (isinstance(right, ast.Name) and right.id in loop_vars
                and isinstance(left, ast.Constant)
                and isinstance(left.value, int) and left.value > 0):
            return True
        return False

    if isinstance(slice_node, ast.Slice):
        # Only the slice LOWER bound being `i + k>0` is forward indexing.
        # The UPPER bound being `i + 1` is the standard Python exclusive
        # end pattern for "include current row", not look-ahead.
        return (
            slice_node.lower is not None and _binop_forward(slice_node.lower)
        )
    return _binop_forward(slice_node)


def _resolve_int(node: ast.AST | None, const_ints: dict[str, int]) -> int | None:
    if node is None:
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        inner = _resolve_int(node.operand, const_ints)
        return -inner if inner is not None else None
    if isinstance(node, ast.Name) and node.id in const_ints:
        return const_ints[node.id]
    return None


def _rule_5_forward_return_reconstruction(scopes: list[_CallbackScope]) -> None:
    """Forward-return reconstruction is forbidden in EVERY callback scope:
    look-ahead via diff(-k)/pct_change(-k)/price[t+1]/price[t] is identical
    semantically regardless of whether it appears in tune, apply, or
    propose_use. Scope-bypass note: helpers reachable from any callback are
    also covered via _collect_callback_scopes transitive resolution.
    """
    for scope in scopes:
        if scope.role not in {"tune", "apply", "propose_use"}:
            continue
        for node in _walk_in_scope(scope):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr in {"pct_change", "diff"}:
                # pct_change(-N), diff(-N), pct_change(periods=-N), diff(periods=-N)
                k_node = node.args[0] if node.args else None
                for kw in node.keywords:
                    if kw.arg == "periods":
                        k_node = kw.value
                k = _resolve_int(k_node, {})
                if k is not None and k < 0:
                    ln, col = _node_line(node)
                    raise AstViolation(
                        5, ln, col,
                        f".{node.func.attr}({k}) reconstructs a forward return",
                    )
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                if _is_shifted_to_future(node.left) and _refers_to_price(node.right):
                    ln, col = _node_line(node)
                    raise AstViolation(5, ln, col,
                                       "forward-return reconstruction: shifted price / current price")


def _is_shifted_to_future(node: ast.AST) -> bool:
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
            and node.func.attr == "shift":
        k_node = node.args[0] if node.args else None
        for kw in node.keywords:
            if kw.arg == "periods":
                k_node = kw.value
        k = _resolve_int(k_node, {})
        return k is not None and k < 0
    return False


def _refers_to_price(node: ast.AST) -> bool:
    if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant) \
            and isinstance(node.slice.value, str) \
            and node.slice.value in {"adj1", "adj2", "price1", "price2"}:
        return True
    if isinstance(node, ast.Attribute) and node.attr in {"adj1", "adj2", "price1", "price2"}:
        return True
    return False


def _rule_6_pure_tune(scopes: list[_CallbackScope]) -> None:
    for scope in scopes:
        if scope.role != "tune":
            continue
        if isinstance(scope.func, ast.Lambda):
            continue
        for node in ast.walk(scope.func):
            if isinstance(node, ast.Global):
                ln, col = _node_line(node)
                raise AstViolation(6, ln, col, "tune callback declares `global`")
            if isinstance(node, ast.Nonlocal):
                ln, col = _node_line(node)
                raise AstViolation(6, ln, col,
                                   "tune callback declares `nonlocal` — closure state "
                                   "may leak between Optuna trials or between walk-forward "
                                   "windows; tune must be a pure function")
            if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                # in-function import of a serialization module
                names: list[str] = []
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                else:
                    names = [(node.module or "").split(".")[0]]
                for n in names:
                    if n in {"pickle", "cloudpickle", "marshal", "joblib", "dill"}:
                        ln, col = _node_line(node)
                        raise AstViolation(6, ln, col,
                                           f"in-function import of serializer '{n}' inside tune")
            if isinstance(node, ast.Call):
                f = node.func
                if isinstance(f, ast.Name) and f.id in {"open"} | _SERIALIZE_METHODS:
                    ln, col = _node_line(node)
                    raise AstViolation(6, ln, col,
                                       f"tune callback calls forbidden function '{f.id}'")
                if isinstance(f, ast.Attribute) and f.attr in _SERIALIZE_METHODS:
                    ln, col = _node_line(node)
                    raise AstViolation(6, ln, col,
                                       f"tune callback serializes via .{f.attr}")


# ---------------------------------------------------------------------------
# Strict apply-causality rules (10, 11, 12)
# ---------------------------------------------------------------------------

# Function names that fit a model on the FULL input — top historical leak
# vectors. Banned anywhere inside the apply call-chain.
_FORBIDDEN_APPLY_REGRESSION_CALLS: frozenset[str] = frozenset({
    "polyfit",       # np.polyfit
    "lstsq",         # np.linalg.lstsq
    "linregress",    # scipy.stats.linregress
    "curve_fit",     # scipy.optimize.curve_fit
    "OLS", "WLS", "GLS",  # statsmodels regressions (blocked at import too)
    "RLM",                # statsmodels robust linear model
    "VAR", "ARIMA", "ARMA", "SARIMAX",  # statsmodels time-series
    "polynomial",    # numpy.polynomial.polynomial fit shortcuts
    "Polynomial",    # numpy.polynomial.Polynomial.fit
    # Closed-form OLS via linear solvers (manual model fitting):
    "inv",           # np.linalg.inv — used in `inv(X.T @ X) @ X.T @ y`
    "pinv",          # Moore-Penrose pseudoinverse — same use
    "solve",         # np.linalg.solve — solves linear system = OLS
    "qr",            # QR decomposition for OLS
    "svd",           # SVD-based regression / PCA fitting on full window
    "eig", "eigh",   # eigendecomposition for PCA / Kalman-style fitting
})

# Methods that aggregate over the FULL series unless preceded by a
# rolling / expanding / ewm view. Banned inside the apply call-chain
# unless the chain has such a prefix.
_FULL_WINDOW_AGG_METHODS: frozenset[str] = frozenset({
    "mean", "std", "var", "median", "quantile",
    "min", "max", "corr", "cov", "skew", "kurt",
    "rank", "sum", "prod",
    "idxmax", "idxmin", "argmax", "argmin",
    "cumsum", "cumprod",
    "polyfit",  # captured above too; redundancy is intentional
    # NaN-aware variants — same semantics, full-window aggregate
    "nanmean", "nanstd", "nanvar", "nanmedian",
    "nansum", "nanprod", "nanmin", "nanmax",
    "nanargmin", "nanargmax", "nanquantile",
    "nanpercentile", "nancumsum", "nancumprod",
    # Alternate names for the same aggregates
    "average",            # np.average — alias of weighted mean
    "percentile",         # np.percentile — same as quantile
    "ptp",                # peak-to-peak range = max - min
    "correlate",          # np.correlate — cross-correlation = trend fit
})

# numpy free-function variants of the same aggregations. Banned when called
# with a reachable apply-scope alias as a positional argument.
_ROLLING_SAFE_METHODS: frozenset[str] = frozenset({"rolling", "expanding", "ewm"})


def _chain_has_safe_rolling(node: ast.AST) -> bool:
    """Walk back through an attribute chain looking for rolling/expanding/ewm.

    Returns True if the receiver chain has a rolling-like operator anywhere,
    which makes the trailing aggregate operate on a windowed view rather than
    the full slice. Mirrors the heuristic from
    `foundation.causality_preflight._chain_has_safe_rolling`.
    """
    current: ast.AST | None = node
    while isinstance(current, ast.Call):
        func = current.func
        if isinstance(func, ast.Attribute):
            if func.attr in _ROLLING_SAFE_METHODS:
                return True
            current = func.value
            continue
        break
    while isinstance(current, ast.Attribute):
        current = current.value
        if isinstance(current, ast.Call):
            return _chain_has_safe_rolling(current)
    return False


def _call_callee_name(call: ast.Call) -> str:
    func = call.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return ""




def _rule_10_no_regression_in_apply(scopes: list[_CallbackScope]) -> None:
    """Block model-fitting calls (polyfit/lstsq/linregress/curve_fit/OLS/…)
    anywhere inside the apply call-chain.

    These historically produced look-ahead bias by estimating parameters on the
    full apply window. Even under prefix-only iteration they remain a hazard
    because they fit on the prefix length, which varies with the bar index —
    keep estimation in `tune` where it operates on the fixed train slice.
    """
    for scope in scopes:
        if scope.role != "apply":
            continue
        for node in _walk_in_scope(scope):
            if not isinstance(node, ast.Call):
                continue
            name = _call_callee_name(node)
            if name in _FORBIDDEN_APPLY_REGRESSION_CALLS:
                ln, col = _node_line(node)
                raise AstViolation(
                    10, ln, col,
                    f"apply callback calls forbidden estimator '{name}()' — "
                    "fit parameters in tune (with study trial suggestions) or "
                    "use rolling/expanding history inside apply",
                )
            # .fit(...) chains: heuristic — block any .fit() in apply except on
            # an optuna study (which uses .optimize, never .fit in practice).
            if isinstance(node.func, ast.Attribute) and node.func.attr == "fit":
                receiver = node.func.value
                receiver_name: str | None = None
                if isinstance(receiver, ast.Name):
                    receiver_name = receiver.id
                elif isinstance(receiver, ast.Attribute):
                    receiver_name = receiver.attr
                if receiver_name not in {"study", "_study"}:
                    ln, col = _node_line(node)
                    raise AstViolation(
                        10, ln, col,
                        f".fit() call on '{receiver_name or 'anonymous'}' inside "
                        "apply is forbidden — model fitting belongs in tune",
                    )


def _trace_chain_root_name(node: ast.AST | None) -> str | None:
    """Walk back through an attribute/subscript/call chain to its root Name.

    Returns the Name.id of the chain's root, or None if it's not a Name
    (e.g., a literal, an arbitrary expression). Used by R11 to check if
    aggregates are operating on apply-scope-local data.
    """
    current: ast.AST | None = node
    seen = 0
    while current is not None and seen < 100:
        seen += 1
        if isinstance(current, ast.Name):
            return current.id
        if isinstance(current, ast.Attribute):
            current = current.value
            continue
        if isinstance(current, ast.Subscript):
            current = current.value
            continue
        if isinstance(current, ast.Call):
            # method call: chain.func.value; free call: no obvious root
            if isinstance(current.func, ast.Attribute):
                current = current.func.value
                continue
            if isinstance(current.func, ast.Name):
                return current.func.id
            return None
        return None
    return None


def _collect_apply_safe_roots(scope: _CallbackScope) -> set[str]:
    """Apply-scope-local symbol names that aggregates are allowed to operate on.

    Includes:
    - all function parameters (the apply slice, ruonia, params)
    - all locally assigned names in the function body

    Anything operating on these is by construction operating on
    prefix-slice-derived data — no architectural way to bring in future
    data from outside (data_loader blocks test, AST guard blocks IO/network/
    env manipulation). So `.std()/.mean()/.var()` on any of these names is
    safe in the Pairs-strict architecture.
    """
    safe: set[str] = set()
    if isinstance(scope.func, ast.Lambda):
        for arg in scope.func.args.args:
            safe.add(arg.arg)
        return safe
    # function parameters
    for arg in scope.func.args.args:
        safe.add(arg.arg)
    # walk body for all local binding sites
    for node in ast.walk(scope.func):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    safe.add(target.id)
                elif isinstance(target, (ast.Tuple, ast.List)):
                    for elt in target.elts:
                        if isinstance(elt, ast.Name):
                            safe.add(elt.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            safe.add(node.target.id)
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
            target = node.target
            if isinstance(target, ast.Name):
                safe.add(target.id)
            elif isinstance(target, (ast.Tuple, ast.List)):
                for elt in target.elts:
                    if isinstance(elt, ast.Name):
                        safe.add(elt.id)
        elif isinstance(node, ast.Lambda):
            # `df.rolling(20).apply(lambda x: x.mean())` — `x` is the
            # rolling-window slice supplied by pandas (≤20 rows), so any
            # aggregate on `x` is local. Without this we'd block legitimate
            # rolling.apply(lambda x: x.mean()) patterns.
            for arg in node.args.args:
                safe.add(arg.arg)
            for arg in node.args.posonlyargs:
                safe.add(arg.arg)
            for arg in node.args.kwonlyargs:
                safe.add(arg.arg)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            # `except Exception as e` — `e` is local
            safe.add(node.name)
        elif isinstance(node, ast.withitem) and node.optional_vars is not None:
            # `with ctx as v` — `v` is local (with-statement is blocked by R6
            # for file IO, but with-statement itself isn't always banned)
            v = node.optional_vars
            if isinstance(v, ast.Name):
                safe.add(v.id)
    return safe


def _rule_11_no_full_window_stats_in_apply(scopes: list[_CallbackScope]) -> None:
    """Block full-window aggregates in apply ONLY when the chain root is not
    an apply-scope-local name.

    In the Pairs-strict architecture, foundation passes apply ONLY a prefix
    slice (≤100 rows ending at the target date) plus ruonia (prefix-aligned)
    and params (a dict). All apply-scope-local variables therefore derive
    from these — `.std()/.mean()/.var()` on any of them computes a local
    statistic of past ≤100 days, NOT a future leak.

    Architectural barriers preventing external data from reaching apply:
    - data_loader blocks test partition without explicit env flag
    - AST guard rules 6/7 block file IO, network, env manipulation
    - foundation never passes future rows into the slice

    So the only case to actually reject is an aggregate on a chain root
    that is NOT a local name (e.g., a literal, a module attribute, or an
    expression we couldn't trace). That's a defensive catch.

    Rolling/expanding/ewm chains pass through unchanged.
    """
    _MODULE_LIKE = {"np", "numpy", "pd", "pandas", "math", "stats", "scipy"}
    for scope in scopes:
        if scope.role != "apply":
            continue
        safe_roots = _collect_apply_safe_roots(scope)
        for node in _walk_in_scope(scope):
            if not isinstance(node, ast.Call):
                continue
            if not (isinstance(node.func, ast.Attribute)
                    and node.func.attr in _FULL_WINDOW_AGG_METHODS):
                continue
            method = node.func.attr
            receiver = node.func.value
            # Free function via module: `np.std(arr)` — check the first arg
            if isinstance(receiver, ast.Name) and receiver.id in _MODULE_LIKE:
                if not node.args:
                    continue
                arg_root = _trace_chain_root_name(node.args[0])
                if arg_root is not None and arg_root in safe_roots:
                    continue
                ln, col = _node_line(node)
                raise AstViolation(
                    11, ln, col,
                    f"{receiver.id}.{method}(...) in apply on a non-local chain "
                    f"(arg root='{arg_root or 'unknown'}') — must operate on "
                    "apply-scope-local data (prefix slice or its derivatives)",
                )
            # Pandas method chain: `x.std()` / `w["col"].diff().std()`
            if _chain_has_safe_rolling(receiver):
                continue
            root = _trace_chain_root_name(receiver)
            if root is not None and root in safe_roots:
                # operating on apply-scope-local data — safe by architecture
                continue
            ln, col = _node_line(node)
            raise AstViolation(
                11, ln, col,
                f".{method}() in apply operates on a chain whose root "
                f"({root or 'unknown'}) is not an apply-scope-local name — "
                "must aggregate on the prefix slice (or derived locals), "
                "or use rolling/expanding",
            )


# ---------------------------------------------------------------------------
# Module-level (non-scoped) rule 1/9 checks for top-level optuna usage
# ---------------------------------------------------------------------------

# Колонки которые foundation/data_loader экспонирует стратегии.
# Чтение любых других колонок (например, close1/close2 для dividend gate)
# создаёт dead code, потому что таких колонок нет в DataFrame.
_EXPOSED_COLUMNS_WHITELIST: frozenset[str] = frozenset({
    # Pair frame columns (apply/tune/propose_use slice)
    "price1", "price2", "adj1", "adj2", "log_ratio",
    # Exogenous macro columns (lagged 1 day at preprocess time)
    "imoex",    # MOEX Total Return Index (mcftrr)
    "usdrub",   # USD/RUB rate
    # RUONIA frame columns (separate parameter — ruonia_window)
    "value", "daily_rate",
    # Synthetic columns которые могут быть привлечены стратегией
    "ret_pair",  # появляется только при scoring, не в apply
    # Standard pandas axis labels
    "index", "date", "columns",
})

# Canonical DataFrame-like parameter names. Foundation hands these names
# as the first positional argument of each callback — strategies are
# expected to use them or a local alias of them.
_DATAFRAME_LIKE_NAMES: frozenset[str] = frozenset({
    "df", "window", "w", "slice", "train", "val", "ruonia", "r",
    "scoring_df", "validate_slice", "train_slice", "ruonia_slice",
    "ruonia_window", "ruonia_validate", "validate_data", "data", "prices",
})


def _collect_df_aliases(scope: _CallbackScope) -> set[str]:
    """Collect names that alias a DataFrame-like parameter in this scope.

    Examples that produce an alias:
      prices = window
      prices = window.copy()
      prices = w.loc[mask]
    """
    df_aliases: set[str] = set()
    # The primary arg is always DataFrame-like (it's the first positional
    # param of tune/apply/propose_use, which foundation passes the slice to).
    if scope.primary_arg:
        df_aliases.add(scope.primary_arg)
    # Also include any classic name encountered as a parameter
    if isinstance(scope.func, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for arg in scope.func.args.args:
            if arg.arg in _DATAFRAME_LIKE_NAMES:
                df_aliases.add(arg.arg)
    # One-level alias tracking
    if isinstance(scope.func, ast.Lambda):
        return df_aliases
    for stmt in scope.func.body:
        for node in ast.walk(stmt):
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                continue
            target = node.targets[0]
            if not isinstance(target, ast.Name):
                continue
            v = node.value
            # `prices = window`
            if isinstance(v, ast.Name) and v.id in df_aliases:
                df_aliases.add(target.id)
                continue
            # `prices = window.copy()`, `prices = window.loc[mask]`,
            # `prices = window.iloc[...]`, `prices = window.dropna()` etc.
            if isinstance(v, ast.Call) and isinstance(v.func, ast.Attribute) \
                    and v.func.attr in {"copy", "loc", "iloc", "dropna",
                                         "fillna", "ffill", "bfill", "shift"}:
                base = v.func.value
                if isinstance(base, ast.Name) and base.id in df_aliases:
                    df_aliases.add(target.id)
                    continue
            # `prices = window.loc[mask]` — actually loc[...] is Subscript
            if isinstance(v, ast.Subscript) and isinstance(v.value, ast.Attribute):
                if isinstance(v.value.value, ast.Name) and v.value.value.id in df_aliases:
                    df_aliases.add(target.id)
    return df_aliases


def _rule_13_no_phantom_columns(scopes: list[_CallbackScope], allowed_columns=None) -> None:
    """Block reads from columns not in the loader whitelist.

    Foundation/data_loader exposes strictly: price1, price2, adj1, adj2,
    log_ratio + RUONIA. Reading any other column is either dead code
    (DataFrame doesn't have such columns) or a deliberate attempt to access
    something LLM "hopes" exists.

    Closes the following bypasses:
      • `col = "usdrub"; w[col]`           — variable column name (folded)
      • `w["clos" + "e1"]`                  — string concat (folded)
      • `prices = w; prices["usdrub"]`     — DataFrame alias tracking
      • `w["close1"]` — direct literal (original)
      • `w[f"close{1}"]`                    — f-string folding

    Underscore-prefix bypass (`w["_close1"]`) is REMOVED — historically used to
    suppress R13 for "internal" columns, but in practice always indicated
    LLM trying to hide a phantom read.
    """
    # Build module-level const string mapping once (covers helper-defined
    # constants like `_USDRUB_COL = "usdrub"`).
    # Resolved when we encounter `w[<Name>]`.
    # Note: module_consts is computed per-call, but R11 is called once.
    exposed = _EXPOSED_COLUMNS_WHITELIST if allowed_columns is None else frozenset(allowed_columns)
    for scope in scopes:
        if scope.role not in ("tune", "apply", "propose_use"):
            continue
        df_aliases = _collect_df_aliases(scope)
        created = set()
        if allowed_columns is not None:
            created = {_fold_string(n.slice) for n in _walk_in_scope(scope)
                if isinstance(n,ast.Subscript) and isinstance(n.ctx,ast.Store)
                and isinstance(n.value,ast.Name) and n.value.id in df_aliases}
        # Collect local const strings within this scope
        local_consts: dict[str, str] = {}
        if not isinstance(scope.func, ast.Lambda):
            for stmt in scope.func.body:
                for n in ast.walk(stmt):
                    if isinstance(n, ast.Assign) and len(n.targets) == 1 \
                            and isinstance(n.targets[0], ast.Name):
                        folded = _fold_string(n.value)
                        if folded is not None:
                            local_consts[n.targets[0].id] = folded
        for node in _walk_in_scope(scope):
            if not isinstance(node, ast.Subscript):
                continue
            # Receiver must be a tracked DataFrame alias
            recv = node.value
            recv_name: str | None = None
            if isinstance(recv, ast.Name):
                recv_name = recv.id
            elif isinstance(recv, ast.Attribute) and recv.attr in {"loc", "iloc"}:
                # `w.loc[:, "usdrub"]` — drop through to base
                base = recv.value
                if isinstance(base, ast.Name):
                    recv_name = base.id
            if recv_name not in df_aliases:
                continue
            # Resolve the subscript key to a string constant
            slc = node.slice
            col: str | None = None
            # Direct string
            folded_col = _fold_string(slc)
            if folded_col is not None:
                col = folded_col
            # Tuple slice for .loc[:, "col"] — index 1 is the column
            elif isinstance(slc, ast.Tuple) and len(slc.elts) >= 2:
                folded_col = _fold_string(slc.elts[1])
                if folded_col is not None:
                    col = folded_col
            # Variable name lookup
            elif isinstance(slc, ast.Name) and slc.id in local_consts:
                col = local_consts[slc.id]
            if col is None:
                continue
            if col in exposed or col in created:
                continue
            ln, ccol = _node_line(node)
            raise AstViolation(
                13, ln, ccol,
                f"чтение колонки '{col}' из DataFrame '{recv_name}' — "
                f"foundation экспонирует только {sorted(exposed)}. "
                "Любая другая колонка это dead code (DataFrame её не содержит).",
            )


def _rule_14_no_backward_write_from_event(scopes: list[_CallbackScope]) -> None:
    """Block 'look-back from future event' write pattern in apply scope.

    Pattern: внутри `for i in range(n):` есть `if event[i]: arr[lo:i] = val`
    где `lo = max(0, i - N)` — то есть стратегия модифицирует ПРОШЛЫЕ
    позиции массива на основании ТЕКУЩЕГО события.

    Это не leak в нашей foundation (signal.iloc[-1] выбрасывает intermediate),
    но семантически выглядит как look-back from future event:
    «обнаружил gap на дне i — заблокирую N дней до него». В live-trading
    на дне i-N эта блокировка невозможна.

    Канонический пример из ранних мутаций exp9:

        for i in range(n):
            if gap_days[i]:
                lo = max(0, i - N)
                blocked[lo:i] = True   # ← блок

    Запрещаем чтобы LLM не генерировала пугающий код, который "выглядит
    как утечка" даже если архитектурно её нет.
    """
    for scope in scopes:
        if scope.role != "apply":
            continue
        for node in _walk_in_scope(scope):
            if not isinstance(node, ast.For):
                continue
            # Loop variable — i (или любое Name)
            if not isinstance(node.target, ast.Name):
                continue
            loop_var = node.target.id
            # Ищем if event[i]: arr[X:i] = ... внутри тела цикла
            # Helper: detect `event[i]` or `not event[i]` as condition keyed by loop var
            def _cond_keyed_by_loop(cond_node: ast.AST) -> bool:
                # Unwrap `not <X>` and `<X> == False` etc.
                if isinstance(cond_node, ast.UnaryOp) and isinstance(cond_node.op, ast.Not):
                    cond_node = cond_node.operand
                if isinstance(cond_node, ast.Subscript):
                    sub_slc = cond_node.slice
                    if isinstance(sub_slc, ast.Name) and sub_slc.id == loop_var:
                        return True
                return False

            # Helper: detect `expr` that references loop var (slice upper, index value)
            def _references_loop_var(n: ast.AST) -> bool:
                if isinstance(n, ast.Name) and n.id == loop_var:
                    return True
                if isinstance(n, ast.BinOp):
                    # `i - 1`, `i + 0` (but i+positive is forward — caught by R4)
                    return _references_loop_var(n.left) or _references_loop_var(n.right)
                return False

            for sub in ast.walk(node):
                if not isinstance(sub, ast.If):
                    continue
                if not _cond_keyed_by_loop(sub.test):
                    continue
                for stmt in sub.body:
                    # Both regular assign (`arr[lo:i] = val`) and augmented
                    # (`arr[lo:i] += val`) are backward-write patterns.
                    if not isinstance(stmt, (ast.Assign, ast.AugAssign)):
                        continue
                    targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
                    for target in targets:
                        if not isinstance(target, ast.Subscript):
                            continue
                        slc = target.slice
                        # Case 1: `arr[X:i]` or `arr[X:i-k]` — slice with loop var in upper
                        if isinstance(slc, ast.Slice):
                            if slc.upper is not None and _references_loop_var(slc.upper):
                                ln, col = _node_line(stmt)
                                raise AstViolation(
                                    14, ln, col,
                                    f"backward-write pattern: на индексе '{loop_var}' "
                                    f"при условии event[{loop_var}] (или not event[{loop_var}]) "
                                    f"записывается slice с upper={ast.unparse(slc.upper)}. "
                                    "Это look-back from future event — в live trading "
                                    f"в момент i={loop_var} нельзя переписать прошлые сигналы. "
                                    "Используйте rolling/expanding окно или "
                                    "распространяйте state через прошлые наблюдения.",
                                )
                        # Case 2: single index `arr[i-k] = val` где k > 0 — тоже look-back-modify
                        elif _references_loop_var(slc):
                            # Reject only if it's `i - k` (positive offset back), not bare `i`
                            if isinstance(slc, ast.BinOp) and isinstance(slc.op, ast.Sub):
                                ln, col = _node_line(stmt)
                                raise AstViolation(
                                    14, ln, col,
                                    f"backward-write pattern: на индексе '{loop_var}' "
                                    f"при условии event[{loop_var}] переписывается "
                                    f"index {ast.unparse(slc)} (прошлая позиция). "
                                    "Look-back from future event — невозможно в live.",
                                )


def _rule_top_level_optuna(tree: ast.AST) -> None:
    for node in _walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "optuna":
            for alias in node.names:
                if alias.name == "create_study":
                    ln, col = _node_line(node)
                    raise AstViolation(1, ln, col,
                                       "`from optuna import create_study` is forbidden; "
                                       "use `from foundation import walkforward as wf` and call wf.create_study()")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def validate_strategy_code(source: str, *, require_cost_aware_objective: bool = False,
                           allowed_columns=None) -> None:
    """Run every rule visitor. Raise `AstViolation` on first breach."""
    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        raise AstViolation(0, e.lineno or 0, e.offset or 0, f"syntax error: {e.msg}") from e

    _link_parents(tree)

    # Module-level rules
    _rule_7_imports_and_dynamics(tree)
    _rule_9_partition_boundary_detection(tree)
    _rule_top_level_optuna(tree)
    _rule_1_walkforward_contract(tree)

    # Scope-aware rules
    scopes = _collect_callback_scopes(tree)
    #
    # R2 (no realized returns in tune) — RETIRED 2026-05-23:
    #   walkforward.py:_sanitize() drops ret_pair/ret1/ret2/pair_return from
    #   the slice BEFORE handing to tune_fn. Additionally, partitioned parquet
    #   files (data_loader.py) physically don't contain these columns.
    #   Any candidate accessing them gets KeyError at runtime — same outcome
    #   as AST guard, just without the educational message.
    #
    if require_cost_aware_objective:
        _rule_2_cost_aware_tune_objective(scopes)
    _rule_3_rolling_into_past(scopes)
    _rule_4_forward_indexing(scopes)
    _rule_5_forward_return_reconstruction(scopes)
    _rule_6_pure_tune(scopes)
    #
    # R8 (signal vs future returns) — RETIRED 2026-05-23:
    #   Same _sanitize() applies to the apply prefix slice (walkforward.py:257)
    #   — realized columns are physically absent from the DataFrame handed to
    #   apply_fn. Comparing signal with ret_pair etc. raises KeyError.
    #   Architecturally redundant.
    #
    # Strict apply-causality additions (post-merge of pairs-compatible branch):
    # R10 (no regression / .fit in apply) — fitting models inside apply is
    # architecturally bad (fit belongs in tune). Not blocked by architecture.
    _rule_10_no_regression_in_apply(scopes)
    # R11 (relaxed 2026-05-21): full-window aggregates allowed IF chain root is
    # apply-scope-local (function param or local var). Blocks aggregates on
    # non-local roots (suspicious patterns).
    _rule_11_no_full_window_stats_in_apply(scopes)
    # R12 (lambda-body stats) — DISABLED. Lambdas in .apply() receive a slice
    # parameter; stats on that parameter are local-scope and safe.
    # R13 (no phantom columns) — kept as LLM-feedback signal. Architecture
    # gives KeyError runtime, R13 gives "available columns are [adj1, adj2,
    # log_ratio, price1, price2, ...]" so the next LLM mutation knows the
    # schema. Removing R13 would slow evolution by ~30% (LLM repeating
    # the same column-name mistakes).
    _rule_13_no_phantom_columns(scopes, allowed_columns)
    # R14 (no backward-write from event) — `for i: if event[i]: arr[:i] = val`
    # patterns. Not blocked by architecture (signals returned as Series, any
    # in-Python manipulation possible). Needed.
    _rule_14_no_backward_write_from_event(scopes)
