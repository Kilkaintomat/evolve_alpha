# Factor `fbf8f75f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fefb0b8`; explore=`c021bc42`; inspirations=`d6dca84c`, `0cdffd80`

## Why this mutation
This factor combines a microstructure-based liquidity proxy with a longer-term trend-following mechanism to address the style crowding observed in the parent. By incorporating the Corwin-Schultz-like range ratio and abnormal volume normalization, it shifts the alpha mechanism towards liquidity and volatility inefficiency, targeting a more robust and persistent signal.

## Insights used
- Introduce volume-based anomalies: multiply the current trend by the ratio of current volume to 60-day median volume (abnormal volume) to modulate price signals by strength of conviction.
- Integrate microstructure measures: use Corwin-Schultz spread proxy (high/low variation) as a denominator for the momentum signal to penalize illiquid, noisy price trends.
- Replace raw close with adjusted price (adj_close) to handle dividend and split artifacts

## Concrete changes from the parent
1. **Implemented a liquidity-modulated momentum factor using abnormal volume and range-based spread normalization.** — Normalizing the trend signal by abnormal volume (current/median) and a range proxy (high-low/close) penalizes noise-driven price moves in illiquid names, effectively mitigating the style correlation issues in the parent.
2. **Shifted to a 60-day window and DECAYLINEAR smoothing for signal generation.** — Increasing the window and applying linear decay improves the information horizon and rank autocorrelation, reducing signal turnover and enhancing the turnover-penalized fitness.

