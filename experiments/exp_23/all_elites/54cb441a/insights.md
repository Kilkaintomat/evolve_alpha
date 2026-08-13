# Factor `54cb441a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`0a3e9f35`; explore=`161af7e8`; inspirations=`ae0de154`, `b8f4900e`

## Why this mutation
I am introducing a non-linear interaction between momentum and liquidity shocks by conditioning the momentum signal on the relative Amihud liquidity state, replacing the simple linear subtractive approach. This addresses the high style correlation by focusing on microstructure-dependent trend persistence, while keeping the rank-based normalization to maintain robustness.

## Insights used
- The signal has high style_max_corr (0.883), indicating it is a clone of existing momentum mechanisms. Shift focus from momentum to price-volume interplay or liquidity-based anomalies to reduce crowding.
- The Amihud shock is combined linearly with raw_signal. Replace with a non-linear interaction—e.g., conditioning momentum on the binary state of the Amihud shock—to better capture liquidity-driven reversals.

## Concrete changes from the parent
1. **Implemented a non-linear liquidity-conditioned momentum mechanism by scaling the momentum signal by a binary threshold derived from the Amihud shock.** — This replaces a simple linear subtraction with a conditional structure, allowing the momentum to only contribute when liquidity conditions are supportive of trend persistence, thereby reducing reliance on standard momentum styles and lowering style_max_corr.
2. **Reduced the smoothing EMA window from 20 to 10 periods.** — This increases signal reactivity, helping to improve RankIC in the presence of rapidly changing microstructure conditions while remaining within the bounds of effective turnover management.

