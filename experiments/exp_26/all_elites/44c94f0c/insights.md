# Factor `44c94f0c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db959d79`; explore=`44baa45b`; inspirations=`d1e3ce01`, `88f8674f`

## Why this mutation
The current factor suffers from excessive smoothing and redundant spread/volatility signals, leading to high autocorrelation and poor recency. I replaced the redundant spread component with an Amihud liquidity ratio, increased the weight of the short-term reversal, and shortened the final smoothing to improve responsiveness.

## Insights used
- Factor is too slow (autocorr 0.99, turnover 24.6). The 60-bar EMA smoothing is excessive, killing local alpha and inflating turnover costs. Reduce EMA window to 10-20 to improve recency.
- The Corwin-Schultz spread mechanism is noisy. Parkinson volatility and spread are both derived from high/low ratios; they are correlated, providing redundant information. Replace one with Amihud liquidity ratio.
- The short-term reversal (-TS_RANK(ret, 5)) is the strongest alpha source. The current composite construction dilutes this with risk factors. Increase relative weight of reversal in the ZSCORE composite.

## Concrete changes from the parent
1. **Replaced the redundant Corwin-Schultz spread estimator with a 60-day Amihud liquidity ratio.** — Corwin-Schultz and Parkinson volatility both heavily rely on the high/low range, creating redundant information. Amihud provides a distinct perspective on price impact per unit of volume, better capturing microstructure friction.
2. **Reduced the final composite EMA smoothing window from 60 to 15 and increased the relative weight of the short-term reversal component.** — Shortening the EMA window improves signal recency, essential for capturing transient alpha. Increasing the weight of the TS_RANK reversal component explicitly prioritizes the most proven alpha source in the current lineage.

