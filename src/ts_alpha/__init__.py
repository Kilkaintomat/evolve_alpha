"""Time-series alpha: per-stock walk-forward classifiers on alpha_448 seed factors.

Contour is separate from the evolution pipeline: it reads the same panel and
seed pool, but trains LightGBM ternary classifiers per stock (plus a pooled
baseline), trades them per arXiv 2509.16707 (Increase Alpha) and reports
per-stock and portfolio metrics over full/VAL/TEST slices.
"""
