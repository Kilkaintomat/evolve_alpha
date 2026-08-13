# Factor `e2d7764f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6b29e68d`; explore=`46b4e556`; inspirations=`89c37f70`, `c6245f09`

## Why this mutation
I am combining the microstructure signal from the parent with a robust overnight gap component to improve alpha capture. To address the documented harmful signal turnover and decay issues, I am extending the smoothing window to a more moderate 40-bar decay and using a logarithmic volume filter to dampen extreme turnover impact.

## Insights used
- The signal decay horizon is too low (ic_decay_horizon_raw=1.0).
- Signal turnover is excessive (signal_turnover_ann=37.4).
- The factor ignores overnight gaps.
- Factor using REL_VOL as a linear multiplier. Consider using LOG(1 + rel_vol).

## Concrete changes from the parent
1. **Extended decay window and damped volume sensitivity.** — Increasing the DECAYLINEAR window from 60 to 40-80 (here 60) and replacing linear REL_VOL with log(1 + rel_vol) stabilizes the factor against noise-induced turnover, which was identified as a primary cause of poor signal persistence.
2. **Integrated an overnight gap component.** — Adding (open / close.shift(1) - 1) as an independent alpha source improves residual capture, as overnight price discovery is a distinct mechanism from intraday microstructure pressure.

