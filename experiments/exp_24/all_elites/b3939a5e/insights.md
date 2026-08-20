# Factor `b3939a5e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`055f7b59`; explore=`f845bf86`; inspirations=`26bf3e6d`, `a038b5ed`

## Why this mutation
The signal structure is preserved to leverage the successful liquidity-risk mechanism while introducing an overnight gap component and non-linear pressure amplification to decouple from pure VWAP-reversal style correlation. This addresses the high signal-turnover and low RankICIR by adding microstructure depth and stabilizing the denominator with a longer volatility lookback.

## Insights used
- [turnover_optimization][harmful][high]
- [mechanism_refinement][beneficial][medium]
- [indicator_combination][beneficial][low]

## Concrete changes from the parent
1. **Integrated an overnight gap component and non-linear pressure amplification.** — Adding (close/open.shift(1)-1) captures discontinuous overnight information not present in intraday VWAP, while SIGNEDPOWER on price-pressure amplifies signals during high-volatility regimes where mean reversion is more pronounced.
2. **Shortened the primary smoothing window and stabilized the volatility normalizer.** — Reduced the DECAYLINEAR window to 126 bars to improve signal reactivity and turnover, and moved the Parkinson volatility window to 60 bars to reduce noise in the liq_risk denominator.

