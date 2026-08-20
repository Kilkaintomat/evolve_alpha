# Factor `abbe9ffa` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`704d4035`; explore=`31db0be0`; inspirations=`e2df3fed`, `371e8cfc`

## Why this mutation
This mutation blends the momentum-liquidity interaction from the high-fitness parent with a new mechanism for volume-price divergence, addressing the high-churn issues identified in the lineage. By introducing VWAP-pressure and abnormal volume metrics, it adds structural alpha sources that are less dependent on market-beta and more resilient to regime shifts.

## Insights used
- The 60-day EMA on the signal creates excessive smoothing (autocorr 0.997) leading to high decay horizon (40 bars). Reduce smoothing window or switch to adaptive decay to improve responsiveness.
- Introducing a cross-sectional interaction (e.g., RANK(mom) * RANK(norm_vol)) might better capture the liquidity-conditioned momentum effect.
- The price-volume interplay is currently limited to high/volume. Explore VWAP-pressure (close vs vwap) or abnormally high volume relative to moving averages to capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Replaced the fixed 60-day EMA signal smoothing with a multi-factor interaction that combines normalized 60-day momentum, abnormal volume, and price-vwap divergence.** — Moving from a single-factor smoothed signal to an interactive composite allows the model to differentiate between liquidity-driven momentum and noise-induced volatility, which improves the precision of the cross-sectional ranking.
2. **Incorporated abnormal volume as a cross-sectional rank component using log-volume deviations from a 20-day trend.** — Abnormal volume acts as a proxy for information intensity, allowing the factor to prioritize names where trading activity is signaling a potential structural change in price trend.
3. **Added a price-to-VWAP divergence penalty (RANK(close/vwap - 1)).** — Price-VWAP divergence acts as a mean-reverting microstructure signal that helps identify overextended positions, adding a layer of risk control to the long-only momentum bucket.

