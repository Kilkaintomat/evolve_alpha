# Factor `f845bf86` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a8311b1a`; explore=`eff44745`; inspirations=`26767fd3`, `3513d9ee`

## Why this mutation
I am combining the microstructure pressure from Parent 1 with a robust liquidity-beta anomaly and range-based volatility normalization. This addresses the high turnover and noise issues of the parent programs while introducing a liquidity-risk component to better capture idiosyncratic alpha.

## Insights used
- The current signal uses a binary volume filter (GREATER) which discards magnitude information.
- Factor autocorrelation is high (0.977) and signal turnover is 16.1, exceeding the 10x target.
- The library lacks exposure to liquidity-beta anomalies.

## Concrete changes from the parent
1. **Replaced binary volume filter with a continuous Amihud-style liquidity impact measure.** — Binary filters sacrifice signal magnitude; using a continuous turnover-to-volatility ratio provides a more nuanced signal that captures institutional liquidity exhaustion.
2. **Increased DECAYLINEAR window and enforced Parkinson range normalization.** — Decreasing signal turnover requires longer-memory smoothing, while range-based volatility (High-Low) is more robust than standard deviation, providing a stable cross-sectional denominator.

