# Factor `3fe097a8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7ce8df27`; explore=`1232d049`; inspirations=`b37f8fc3`, `8549a8a1`

## Why this mutation
This model addresses high signal turnover (202.6) and Martin ratio inconsistency by augmenting the existing trend/reversal framework with a volatility-weighted path quality filter. By replacing high-churn components with lower-frequency microstructure signals and implementing adaptive smoothing via decay linear functions, we expect to optimize the rank autocorrelation and stabilize the long-only book path.

## Insights used
- High turnover (signal_turnover_ann=202.6) relative to factor_autocorr_raw=0.51 indicates the signal is too noisy. Increase decay windows or add stronger smoothing to improve rank stability and reduce turnover costs.
- The negative martin_recency (-3.55) suggests inconsistent performance across time. Replace the linear RUONIA_trend filter with a non-linear regime-switching logic that triggers only when volatility exceeds historical thresholds.
- Introduce a 'gap-risk' component using overnight returns (o / close.shift(1)) to capture information diffusions, which is currently absent but likely to provide orthogonal signal to intraday reversal.

## Concrete changes from the parent
1. **Implemented a regime-aware volatility filter using TS_STD of residual returns instead of linear RUONIA trends.** — Linear trends are often blind to sudden regime shifts. By basing the filter on relative residual volatility, the factor automatically scales down in high-uncertainty environments, improving the Martin ratio.
2. **Integrated an overnight gap component as an orthogonal signal to the intraday reversal.** — Overnight returns capture information diffusion that intraday price action misses, providing a diversification layer that reduces style correlation.
3. **Increased reliance on DECAYLINEAR (120-bar) for trend signals to dampen high-frequency noise.** — The previous turnover was excessive due to short-window momentum; increasing the decay window lowers signal churn and trading costs, directly improving the turnover-adjusted fitness.

