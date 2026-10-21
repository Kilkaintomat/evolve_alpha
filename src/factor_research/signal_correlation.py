"""Pairwise cross-sectional correlations, optionally restricted to signal tails."""
import numpy as np


def signal_correlations(values, *, mode="full", k=10, min_names=20):
    """Rows are signals, columns are stocks; tail union is defined separately per pair.

    Select each signal's k highest and k lowest finite values, then correlate on
    the union of those names where both signals are finite. Ties use column order.
    Unknown/constant correlations are NaN, never evidence of diversification.
    """
    x = np.asarray(values, dtype=float)
    valid = np.isfinite(x)
    if mode not in {"full", "tails"} or k < 1 or min_names < 2:
        raise ValueError("correlation: mode full/tails, k >= 1 and min_names >= 2 required")
    tail = valid.copy()
    if mode == "tails":
        tail[:] = False
        for row in range(len(x)):
            names = np.flatnonzero(valid[row])
            if len(names) < 2 * k:
                valid[row] = False
                continue
            order = names[np.argsort(x[row, names], kind="stable")]
            tail[row, np.r_[order[:k], order[-k:]]] = True
    m, t = valid.astype(float), tail.astype(float)
    a = np.where(valid, x, 0.0)
    # Pearson is invariant to per-row affine transforms. Center/scale before the
    # matrix sums so large raw levels do not erase variance through cancellation.
    scale = np.max(np.abs(a), axis=1, keepdims=True)
    a = np.divide(a, scale, out=np.zeros_like(a), where=scale > 0)
    mean = np.divide(a.sum(axis=1, keepdims=True), m.sum(axis=1, keepdims=True),
                     out=np.zeros((len(a), 1)), where=m.sum(axis=1, keepdims=True) > 0)
    a = np.where(valid, a - mean, 0.0)
    scale = np.max(np.abs(a), axis=1, keepdims=True)
    a = np.divide(a, scale, out=np.zeros_like(a), where=scale > 0)
    # Inclusion-exclusion gives pair-specific tail unions without an F x F x N tensor.
    def pair_sum(left, right):
        return (left * t) @ right.T + left @ (right * t).T - (left * t) @ (right * t).T
    n = pair_sum(m, m)
    sx, sx2, sxy = pair_sum(a, m), pair_sum(a * a, m), pair_sum(a, a)
    with np.errstate(divide="ignore", invalid="ignore"):
        cov = sxy - sx * sx.T / n
        var = np.maximum(sx2 - sx * sx / n, 0.0)
        denominator = np.sqrt(var * var.T)
        corr = cov / denominator
    return np.where((n >= min_names) & (denominator > 1e-14), np.clip(corr, -1, 1), np.nan)
