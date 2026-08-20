# Factor `aa1a6396` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`48bc6f91`; explore=`57690192`; inspirations=`62137944`, `a95cdd40`

## Why this mutation
I am introducing a cross-sectional Z-score of the relative momentum (distance to 252-day high) as a stabilizing anchor, while reducing the decay window to capture more responsive microstructure signals. This balances the need for persistence (to reduce turnover) with the requirement for meaningful RankIC.

## Insights used
- The factor has high turnover (273.5) and autocorrelation (0.949), causing large turnover penalties. Shift toward slower, more persistent signals by increasing the EMA window from 30 to 100+ bars.
- Introduce a 'distance to high' component (close/TS_MAX(high, 252)) as a momentum-reversal anchor to complement the current liquidity-pressure mechanism and improve the low RankIC (0.0016).
- Replace linear scaling with a rank-based liquidity filter to reduce style overlap with canonical liquidity factors.

## Concrete changes from the parent
1. **Integrated a normalized 'distance to rolling high' momentum component into the signal core.** — Adding a long-term momentum anchor (relative to 252-day peak) helps differentiate between structural trends and noise-driven microstructure reversals, improving the RankIC.
2. **Adjusted the EMA smoothing window to 90 bars to balance signal persistence with responsiveness.** — The previous 120-bar window was too slow, leading to stale signals; 90 bars provides a more optimal trade-off between turnover cost and alpha decay.
3. **Replaced raw liquidity scaling with rank-based normalization.** — Rank-normalization mitigates the influence of outliers in volume/value metrics, which is crucial for cross-sectional consistency.

