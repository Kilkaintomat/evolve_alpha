"""Fixed harness for the alpha-factor evolution pipeline.

Ports the evolve_strategies harness primitives that the LLM never mutates:
walk-forward (prefix-only), AST guard, partition splits with test-lock,
causality preflight, scoring and metric helpers. New for the factor domain:
panel_loader (cross-section), signal_from_factor, eval_protocol.

Import submodules directly (for example `from foundation.scoring import
sharpe_from_returns`) to avoid eager import cascades.
"""
