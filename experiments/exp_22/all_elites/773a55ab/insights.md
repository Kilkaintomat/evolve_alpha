# Factor `773a55ab` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d824a586`; explore=`04c6c84b`; inspirations=`b37f8fc3`, `8cc6ed93`

## Why this mutation
This mutation preserves the macro-conditioned residual momentum mechanism from the target program while replacing the rigid binary USDRUB filter with a continuous sigmoid trend mapping to reduce signal volatility. Additionally, a liquidity-adjusted VWAP-Close pressure term is integrated to leverage microstructure friction insights, aiming to improve responsiveness and reduce the sluggishness identified in the lineage.

## Insights used
- [strategy_mutation][fragile][medium]
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]

## Concrete changes from the parent
1. **Replaced binary USDRUB trend filtering with a continuous sigmoid function of the trailing 60-day price log-change.** — Binary filters often cause sharp, high-variance jumps in signal ranks at regime boundaries. Using a sigmoid mapping (logistic-like) creates a smooth, adaptive transition, which should improve the Martin ratio by tempering regime-flipping volatility.
2. **Introduced a liquidity-weighted intraday pressure indicator using the difference between VWAP and Close relative to ruble turnover.** — The lineage showed poor consistency in recent regimes. Incorporating volume-weighted price pressure captures intraday execution friction and institutional accumulation/distribution patterns, diversifying the factor away from pure momentum.
3. **Reduced the smoothing window of the final rank from 12 days to 5 days, while decreasing the trend estimation window.** — High signal_turnover_ann and ic_decay_horizon_raw indicate a sluggish, low-responsiveness signal. Reducing the smoothing period increases the signal's information decay rate, improving the RankICIR by allowing the factor to react faster to recent market shifts.

