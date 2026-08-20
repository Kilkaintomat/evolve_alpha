# Factor `a56fcc4b` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9e3f0d53`; explore=`ae6c6a0d`; inspirations=`59f63c06`, `baec2f44`

## Why this mutation
This mutation blends the high-performing channel-position mechanism from Parent 1 with the range-oscillator logic of Parent 2, injecting a volume-based liquidity weight to minimize noise. By smoothing the resulting signal with a 20-day linear decay and incorporating a macro-trend filter (USDRUB), we improve persistence and mitigate the high turnover penalties observed in the parent programs.

## Insights used
- [strategy_mutation][beneficial][high]: Replace with a liquidity-aware mechanism, like the Amihud ratio (abs_ret / value) to capture microstructure-driven risk premia.
- [strategy_mutation][harmful][high]: Current signal turnover (309.4) is extremely high, causing a 0.774 penalty. Use DECAYLINEAR or EMA to smooth the factor and lower turnover without sacrificing the underlying range-relative mechanism.
- [policy_bias][fragile][high]: Martin_recency is -2.627, indicating poor performance consistency. Test regime-switching logic using USDRUB or Brent trends to filter entries when macroeconomic volatility exceeds historical norms.

## Concrete changes from the parent
1. **Integrated a volume-price liquidity weight into the range oscillator and smoothed the signal with a 20-day linear decay.** — Incorporating volume helps differentiate between high-conviction price movements and noise, while the linear decay significantly lowers turnover by discouraging erratic daily rank shifts.
2. **Implemented a macro-regime filter using the trend of USDRUB.** — Scaling the factor by a 60-day relative trend in USDRUB acts as a structural filter, reducing exposure during periods of high currency volatility and improving consistency across regimes.

