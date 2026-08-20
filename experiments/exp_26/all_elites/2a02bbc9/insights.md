# Factor `2a02bbc9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4351dc7b`; explore=`faae0f90`; inspirations=`2d3a2067`, `ccf2a15a`

## Why this mutation
I am shifting the mechanism from lagging EMA-based smoothing to a more responsive, volume-weighted microstructure alpha, while incorporating volatility-regime conditioning to improve signal persistence and reduce turnover cost. By replacing the generic macro gate with a volatility-based adaptive filter, I aim to enhance signal sensitivity during market stress without sacrificing stability.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal persistence (factor_autocorr_raw=0.96) is inefficient; the EMA(60) over-smooths, leading to high signal turnover (39.2). Reduce EMA window to 20-30 to balance decay vs. turnover.
- [strategy_mutation][neutral][medium]: The macro regime gate (USDRUB 20-day trend) has a low impact (martin_recency -4.26). Replace with a volatility-regime gate using Parkinson range volatility to adapt to market stress more dynamically.

## Concrete changes from the parent
1. **Replaced the 60-day EMA signal smoothing with a 20-day DecayLinear window and incorporated Parkinson range volatility (high/low) as an adaptive regime gate.** — Reducing the smoothing window improves signal responsiveness, while the Parkinson-based regime gate provides a more granular adaptation to market volatility than a simple FX-trend gate, helping to align the signal intensity with prevailing microstructure risk.
2. **Replaced generic USDRUB macro gate with a volatility-conditioned adaptive multiplier based on rolling Parkinson range.** — This allows the factor to automatically reduce exposure during volatile regimes (where noise dominates signal), which is expected to improve the Sharpe ratio and reduce the drawdown profile.

