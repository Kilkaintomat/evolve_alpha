"""Magnitude allocation and partial rebalancing with immovable holdings.

Hard limits apply to new/free positions. Frozen holdings cannot be corrected by
a fictitious trade: unavoidable gross/cap and neutrality residuals are reported.
"""
from __future__ import annotations
import numpy as np
from factor_portfolio.beta_neutral import CAP


def signal_weights(members, score, beta, n_names):
    w = np.zeros(n_names)
    ix = np.array(sorted(members), dtype=int)
    if len(ix) < 4:
        return w, True, 0.
    if not np.isfinite(score[ix]).all() or not np.isfinite(beta[ix]).all():
        return w, False, 0.
    # Common scaling protects the solve and preserves relative centered values.
    s = score[ix].copy()
    scale = np.max(np.abs(s))
    if scale == 0:
        return w, True, 0.
    s /= scale
    s -= s.mean()
    a = np.vstack([np.ones(len(ix)), beta[ix]])
    x = s - a.T @ (np.linalg.pinv(a @ a.T, rcond=1e-12) @ (a @ s))
    norm = np.abs(x).sum()
    if norm < 1e-12:
        return w, True, 0.
    retained = float(np.linalg.norm(x) / max(np.linalg.norm(s), 1e-12))
    x /= norm
    x *= min(1., CAP / max(np.abs(x).max(), 1e-12))
    w[ix] = x
    return w, bool(np.max(np.abs(a @ x)) < 1e-7), retained


def bounded_gross(x, budget, cap=CAP):
    """Euclidean projection onto the capped L1 ball."""
    if budget <= 0:
        return np.zeros_like(x)
    z = np.abs(x)
    if np.minimum(z, cap).sum() <= budget:
        return np.clip(x, -cap, cap)
    lo, hi = 0., float(z.max())
    for _ in range(45):
        mid = (lo + hi) / 2
        if np.minimum(np.maximum(z-mid, 0), cap).sum() > budget:
            lo = mid
        else:
            hi = mid
    return np.sign(x) * np.minimum(np.maximum(z-hi, 0), cap)


def constrained_free_target(desired, positions, after, frozen, eligible, beta):
    """Project free target toward joint neutrality; always keep hard free limits.

    Dykstra alternates affine neutrality and the capped gross ball. If the
    intersection is infeasible (or not converged), execute the bounded iterate
    and expose its residual instead of blocking the whole portfolio.
    """
    target = np.zeros_like(desired)
    target[frozen] = positions[frozen] / after
    ix = np.flatnonzero(eligible & ~frozen)
    if not len(ix):
        return target
    budget = max(0., 1.-np.abs(target[frozen]).sum())
    known = np.isfinite(beta[frozen]).all()
    a = np.vstack([np.ones(len(ix)), beta[ix]]) if known else np.ones((1, len(ix)))
    rhs = np.array([-target[frozen].sum(), -beta[frozen] @ target[frozen]]) if known else np.array([-target[frozen].sum()])
    inv = a.T @ np.linalg.pinv(a @ a.T, rcond=1e-12)
    x = desired[ix].copy()
    p = np.zeros_like(x); q = np.zeros_like(x)
    for _ in range(80):
        y = x+p
        z = y + inv @ (rhs-a@y)
        p = y-z
        y = z+q
        new = bounded_gross(y, budget)
        q = y-new
        if np.max(np.abs(new-x)) < 1e-10 and np.max(np.abs(a@new-rhs)) < 1e-8:
            x = new
            break
        x = new
    target[ix] = x
    return target


def fund_partial(positions, nav, desired, fee, frozen, eligible, beta):
    """Fees are charged only on executable changes; frozen notionals stay exact."""
    after = nav
    for _ in range(30):
        w = constrained_free_target(desired, positions, after, frozen, eligible, beta)
        proposed = w*after
        proposed[frozen] = positions[frozen]
        traded = float(np.abs(proposed-positions).sum())
        updated = nav-fee*traded
        if updated <= 0:
            raise ValueError('B2 exhausted equity paying partial rebalance fees')
        if abs(updated-after) < 1e-12*max(nav, 1.):
            break
        after = updated
    paid = fee*traded
    if not np.isclose(nav-paid, after, rtol=1e-10, atol=1e-12):
        raise ValueError('Partial rebalance cash accounting did not converge')
    return proposed, nav-paid-float(proposed.sum()), paid, traded
