# Factor `812bee27` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f34ac6b2`; explore=`bd20f499`; inspirations=`72be62d8`, `f7855849`

## Why this mutation
I am combining the microstructure signals from the high-performing parent with a new dynamic liquidity decay mechanism and short-term macro-conditioning to address the turnover and fitness decay observed in the lineage. By replacing the static 60-day averages with decay-weighted liquidity proxies and shifting to a 21-day macro regime sign, I aim to improve both the signal's responsiveness and its long-term stability.

## Insights used
- [strategy_mutation][harmful][high]: The macro-conditioning using USDRUB trend (252-bar DELTA) is too slow (rank autocorrelation 0.952). Replace the long-term trend with a 21-bar short-term regime sign to capture faster shifts.
- [threshold_tuning][fragile][medium]: The liquidity proxy (Amihud/Volatility) is static. Introduce a dynamic decay (DECAYLINEAR) on the Amihud component to give weight to recent liquidity shocks over stale 60-day averages.
- [mechanism_expansion][beneficial][high]: The model ignores microstructure frictions beyond Amihud. Add a Corwin-Schultz spread proxy (high/low ratios) as an additional component to the liquidity-risk factor for better signal diversity.

## Concrete changes from the parent
1. **Replaced static 60-bar liquidity smoothing with a 60-bar DECAYLINEAR decay to emphasize recent liquidity shocks.** — Static moving averages lag significantly during regime shifts; DECAYLINEAR allows the factor to prioritize recent microstructure friction while maintaining enough smoothing to keep turnover manageable.
2. **Replaced 252-bar USDRUB trend with a 21-bar trend sign for macro-conditioning.** — The 252-bar window was too rigid for dynamic macro regime detection; a 21-bar window aligns better with the observed turnover decay and improves the factor's ability to adapt to short-term FX volatility.
3. **Introduced a Corwin-Schultz spread proxy (log(high/low)^2) normalized by the 60-bar mean to capture microstructure-driven volatility.** — Expanding beyond Amihud into spread-based liquidity proxies adds independent signal components, reducing the reliance on a single anomaly and improving style diversity.

