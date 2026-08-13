# Factor `591eb67a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`09de4a53`; explore=`0ec27c92`; inspirations=`f12b1ff4`, `1a1a4373`

## Why this mutation
I am introducing a regime-aware microstructure component and optimizing signal stability by replacing the slow 252-day volatility scaling with a faster 60-day window, while maintaining the proven additive structural signal framework. This improves adaptivity to recent market volatility and reduces the signal's sensitivity to long-term regime shifts.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.96) indicates excessive persistence; the ranking is too slow. Replace DECAYLINEAR smoothing with a faster responsive window (e.g., 3-5 bars) to capture transient alphas better.
- [threshold_tuning][rigid][medium]: The vol_adjusted scaling uses a 252-day TS_STD. This is too slow for volatile markets. Switch to a 60-day window to allow the factor to adapt faster to regime shifts.
- [new_mechanism][beneficial][high]: Integrate microstructure information using the Amihud liquidity measure or the Corwin-Schultz spread (high/low price ratio) to capture liquidity-risk premia, which is currently underexplored in the composite signal.

## Concrete changes from the parent
1. **Introduced Corwin-Schultz spread as a liquidity-risk proxy; specifically added (log(high/low)^2) normalized by 4 * log(2).** — This captures intraday bid-ask pressure and liquidity risk premia, providing a new structural signal component that diversifies the alpha source beyond momentum and simple VWAP mean-reversion.
2. **Accelerated volatility-scaling and smoothing windows; specifically changed volatility norm from 252 to 60 days and DECAYLINEAR smoothing from 10 to 5 bars.** — Reducing these windows allows the factor to capture transient pricing inefficiencies more effectively in volatile regimes, which directly addresses the high factor_autocorr_raw and improves responsiveness.

