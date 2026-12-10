"""Build an ordinary alpha entrypoint from a proposed factor expression."""
from __future__ import annotations

import ast

# Signatures: x = a signal, w = a positive integer number of trailing bars.
SIGNATURES = {
    **dict.fromkeys(("RANK", "ZSCORE", "SCALE", "LOG", "SIGN"), "x"),
    **dict.fromkeys(("SHIFT", "DELTA", "TS_MEAN", "TS_STD", "TS_MAX", "TS_MIN",
                    "TS_RANK", "TS_SUM", "TS_ARGMAX", "TS_ARGMIN", "TS_SKEW", "EMA", "DECAYLINEAR"), "xw"),
    "TS_CORR": "xxw",
    "REGBETA": "xxw",
}
FIELDS = ("open", "high", "low", "close", "volume", "value", "vwap")


def expression(text):
    if not isinstance(text, str) or len(text) > 2000:
        raise ValueError("Expected one factor expression of at most 2000 characters")
    tree = ast.parse(text.strip(), mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError("Expression is too large")
    operators, fields = set(), set()

    def check(node):
        if isinstance(node, ast.Name) and node.id in (*FIELDS, "parent"):
            fields.add(node.id)
        elif isinstance(node, ast.Constant) and type(node.value) in (int, float) and abs(node.value) <= 1e6:
            pass
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            check(node.operand)
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
            check(node.left)
            check(node.right)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in SIGNATURES:
            signature = SIGNATURES[node.func.id]
            if node.keywords or len(signature) != len(node.args):
                raise ValueError(f"Wrong arguments for {node.func.id}")
            operators.add(node.func.id)
            for kind, arg in zip(signature, node.args):
                if kind == "w":
                    if not isinstance(arg, ast.Constant) or type(arg.value) is not int or not 1 <= arg.value <= 504:
                        raise ValueError("Trailing window must be an integer in [1, 504]")
                else:
                    check(arg)
        else:
            raise ValueError("Unsupported expression element: " + ast.dump(node)[:120])

    check(tree.body)
    if not fields or (isinstance(tree.body, ast.Name) and tree.body.id == "parent"):
        raise ValueError("Expected a new signal")
    return ast.unparse(tree.body), sorted(operators), sorted(fields)


def candidate_source(parent_source, proposal, step):
    formula, operators, fields = expression(proposal)
    parts = []
    if "parent" in fields:
        module = ast.parse(parent_source)
        entry, = [n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == "entrypoint"]
        entry.name = f"_parent_{step}"
        parts.append(ast.unparse(module))
    if operators:
        parts.append("from helper import " + ", ".join(operators))
    body = ["def entrypoint(panel):"]
    for field in fields:
        value = f"_parent_{step}(panel)" if field == "parent" else f'panel["{field}"].unstack("secid")'
        body.append(f"    {field} = {value}")
    body.append("    return " + formula)
    return "\n\n".join([*parts, "\n".join(body)]) + "\n"


def messages(brief, parent, parent_source, objective, book):
    from foundation.trading_calendar import execution_indicators, policy

    from alpha_runtime.evolution_brief import B2_FINAL, F2_OBJECTIVE

    target = f"Maximize configured TRAIN fitness {objective} (evaluation book {book})."
    if objective == "f2_ic":
        from alpha_factors.validate import TURNOVER_PENALTY
        target = f"{F2_OBJECTIVE} λ = {TURNOVER_PENALTY:g}."
    system = brief.rstrip()
    for instruction in (B2_FINAL, execution_indicators(policy())):
        if instruction not in system:
            system += "\n" + instruction
    vocabulary = ", ".join(f"{op}({', '.join(sig)})" for op, sig in SIGNATURES.items())
    return [
        {"role": "system", "content": system + "\nReturn exactly one JSON object with the string field expression. "
         "Use arithmetic (+ - * /), parent (the selected signal), or price/volume fields: " + ", ".join(FIELDS) +
         ". Functions: " + vocabulary + ". x denotes a signal; w is a trailing window of 1 to 504 bars."},
        {"role": "user", "content": f"{target} Improve the following parent. "
         f"Parent {parent['id']} has measured TRAIN fitness {parent['fitness']:.6g}.\n{parent_source}"},
    ]
