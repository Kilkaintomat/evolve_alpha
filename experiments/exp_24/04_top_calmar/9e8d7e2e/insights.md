# Factor `9e8d7e2e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2f23d608`; explore=`a72490c4`; inspirations=`d47af0b4`, `bd4524e7`

## Why this mutation
I am synthesizing the high-alpha residual momentum mechanism with a new liquidity-focused microstructure component (turnover-adjusted residual return) to address the high signal turnover observed in Parent 1 while improving the style diversity. By replacing coarse value-based normalization with turnover-ratio based normalization and shortening the beta estimation window, I expect to improve both regime responsiveness and rank stability.

## Insights used
- The factor relies on Amihud-based momentum (idiosyncratic_ret/value). High factor_autocorr_raw (0.968) and turnover suggest the signal is too slow. Introduce faster information components like overnight gaps or high-frequency microstructure signals.
- The use of 'value' as a denominator for liquidity-adjustment is standard but coarse. Replace 'value' with 'turnover' (volume/shares outstanding) to better reflect relative liquidity across different market caps.
- The beta estimation window (252) is long. While stable, it might lag regime shifts. Test shorter windows (63/126) for REGBETA to capture more dynamic beta-neutralization in the current market regime.

## Concrete changes from the parent
1. **Replaced 'value' with 'turnover' ratio (volume / shares outstanding) for liquidity adjustment.** — Using relative turnover better captures the trading frequency and liquidity depth compared to ruble-denominated volume, which is biased by price level. This enhances the cross-sectional comparability of the liquidity-adjusted momentum signal.
2. **Shortened the REGBETA estimation window from 252 to 63 days.** — A 63-day window allows the beta-neutralization to react more quickly to shifting market regimes, reducing the residual 'drift' into index-correlated noise and improving the precision of the idiosyncratic return.
3. **Added a short-term (5-day) gap signal to complement the slow momentum trend.** — Adding a faster component (overnight gap reversal) offsets the lag introduced by the 120-day DECAYLINEAR, helping the signal capture short-term information while the long-term trend maintains persistence.

