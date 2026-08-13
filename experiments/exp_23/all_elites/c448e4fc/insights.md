# Factor `c448e4fc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77afc7ee`; explore=`e788db0b`; inspirations=`cf3d1828`, `0150167a`

## Why this mutation
I am introducing a macro-conditioned liquidity signal that interacts with price trend and turnover ratio, addressing the rigid nature of the parent's momentum signal while incorporating regime-adaptive components. This reduces style correlation by shifting from raw momentum to a turnover-conditioned return profile.

## Insights used
- The current liquidity proxy (momentum/volume) is highly correlated with price momentum (style_max_corr 0.76). Introduce a nonlinearity or interaction with turnover ratio to reduce style overlap.
- The factor lacks a macro-conditioned tilt. Multiply the momentum component by a signed trend of USDRUB or Brent (e.g., TS_MEAN(delta(usdrub), 20)) to adapt to regime shifts.

## Concrete changes from the parent
1. **Implemented a macro-adaptive return multiplier using USDRUB trend to shift momentum orientation based on currency regime.** — This allows the factor to capture regime-specific performance, reducing reliance on pure historical momentum and potentially improving consistency across market cycles (Martin_recency).
2. **Switched from absolute volume to daily turnover ratio (volume / shares outstanding) for liquidity normalization, combined with an interaction term between momentum and recent turnover volatility.** — Using turnover ratio removes size-cap bias, and the interaction with turnover volatility helps filter out low-conviction price moves, lowering signal noise and turnover.

