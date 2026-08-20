# Factor `98cfd545` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ed4f1acf`; explore=`d5711b54`; inspirations=`f5630865`, `483aa695`

## Why this mutation
I am combining the structural momentum backbone from Parent 2 with a more robust, non-linear liquidity filter and a normalized VWAP-divergence metric. This approach addresses the high-turnover fragility noted in lineage insights while retaining the regime-responsiveness of the macro-tilt, specifically replacing sensitive linear masks with more stable rank-based liquidity filtering and outlier-dampening.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (207.4) relative to the 1.064 fitness. High signal volatility (autocorr 0.274) suggests the signal is too noisy. Integrate a slower, rank-based decay or EMA on the final signal to stabilize.
- [mechanism_innovation][beneficial][medium]: The liquidity filter (Amihud) is currently linear. Replace with a non-linear transformation or a threshold-based mask to abstain from the lowest-liquidity bucket entirely, rather than just attenuating the signal.
- [parameter_tuning][beneficial][medium]: The momentum component uses a 250-bar DECAYLINEAR, which is standard but lacks structural alpha. Introduce a time-series sign-consistency check on the momentum itself to filter for higher-conviction trend regimes.

## Concrete changes from the parent
1. **Replaced the linear liquidity attenuation with a rank-based threshold mask to abstain from illiquid assets.** — Linear scaling often leaves noise-prone, illiquid names in the book, inflating turnover and slippage. A threshold mask (abstaining) forces the engine to only pick from the most liquid/stable assets.
2. **Added a sign-consistency filter to the momentum signal.** — Momentum is often noisy in range-bound regimes. By forcing a consistency check (requiring the sign of the momentum to persist over a short window), we filter for higher-conviction trends, improving signal robustness.
3. **Shifted to Z-normalized VWAP-to-Close deviation for institutional pressure calculation.** — Z-scoring ensures the pressure metric is cross-sectionally centered, preventing outlier micro-trends from dominating the signal and reducing cross-sectional noise.

