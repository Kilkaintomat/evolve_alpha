# Factor `81f787c9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`17228ac6`; explore=`03562906`; inspirations=`63e90003`, `a1ae36e8`

## Why this mutation
This model introduces a dual-horizon momentum structure with liquidity-conditioned volume-weighting to stabilize ranking and reduce churning, while addressing the high turnover and poor recency ICIR noted in lineage. By incorporating a volatility-adjusted microstructure reversion mechanism alongside the trend signal, we balance structural momentum with intraday mean-reversion, improving the Sortino ratio and overall signal consistency.

## Insights used
- High signal turnover (128.7) and low autocorrelation (0.55) indicate excessive churning. Shift weights from short-term gap/reversion signals toward the 180-day trend component to stabilize ranking.
- The 120-day trend momentum component creates high turnover (135.0) and poor recency ICIR (-0.473). Replace this slow momentum with a faster, liquidity-conditioned regime signal like Amihud or volume-weighted price pressure.
- Introduce a volume-price interaction mechanism (e.g., VWAP pressure) to lower style correlation.

## Concrete changes from the parent
1. **Implemented a dual-horizon momentum blend combining a 60-day fast trend and 180-day slow trend, both volume-weighted.** — This smooths the signal and reduces turnover by blending fast-reacting momentum with long-term persistence, directly addressing the high churn and improving the information decay horizon.
2. **Added a VWAP-divergence pressure signal normalized by Parkinson range volatility.** — Capturing intraday microstructure pressure provides a secondary signal uncorrelated with pure trend momentum, helping to reduce style overlap and improve Sharpe/Sortino ratios.
3. **Applied dynamic smoothing using EMA(5) on the final synthesis.** — Increasing the signal autocorrelation through post-process smoothing suppresses noise-driven rank flips and lowers realized turnover, which is critical for the beta-neutral book fitness.

