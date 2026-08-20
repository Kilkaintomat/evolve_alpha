# Factor `8899a0df` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`549f42c9`; explore=`37d1496a`; inspirations=`0d6ac053`, `23b5bf89`

## Why this mutation
The current factor suffers from high turnover and inconsistent risk-adjusted returns (negative Martin ratio). I am implementing a structural improvement by replacing the simplistic vol-of-vol dampener with a robust drawdown-based risk filter and increasing the smoothing frequency to align with the 252-day recency-weighted fitness target.

## Insights used
- [turnover_reduction]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Replaced the volatile 'vol-of-vol' dampener with a 'max-drawdown' risk filter based on the trailing 60-day price path.** — High turnover requires more stable risk filtering; a drawdown-based filter is more persistent and directly addresses the negative Martin ratio by avoiding entries during trending-down regimes.
2. **Increased signal smoothing windows from 252/504 to a unified 504-bar DecayLinear.** — Single-window, longer-horizon smoothing reduces rank-churn and lowers the turnover penalty, which is currently the primary drag on fitness (49.8 turnover).
3. **Added an abnormal volume ratio component (current volume / 60-day median volume) to the signal synthesis.** — Integrating volume-price interplay captures liquidity-pressure anomalies that are currently under-represented in the factor, improving the signal's information content beyond price-level ratios.

