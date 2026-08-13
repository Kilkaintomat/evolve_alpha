# Factor `549f42c9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1ba3e7c6`; explore=`6729f259`; inspirations=`d6a9c5f3`, `0599a098`

## Why this mutation
The parent signals are overly stable and stagnant due to aggressive smoothing (EMA 40) and high autocorrelation. I am introducing a more responsive regime-switching mechanism and rebalancing the alpha components to prioritize volume-based liquidity dynamics which have shown promise in parent lineage, while removing noise-amplifying non-linearities.

## Insights used
- The factor uses DECAYLINEAR(140) for smoothing, resulting in a very high rank autocorrelation (0.996). While low turnover is good, the signal may be overly stagnant. Shift toward faster response.
- The regime filter uses a tanh(10 * diff) function. The 10 multiplier might be too aggressive, causing binary-like regime switches. Try reducing the slope parameter to 5 to allow more nuanced market participation.
- The inclusion of SIGNEDPOWER(..., 1.2) magnifies noise in the residualized signal. Remove this exponent to preserve original signal distribution and reduce potential tail-risk in ranks.

## Concrete changes from the parent
1. **Replaced aggressive non-linear power transform (SIGNEDPOWER 1.2) with a linear regime-modulated alpha, and softened the tanh regime filter slope from 10 to 5.** — High-power transforms in noisy regimes amplify transient price action, causing unnecessary turnover and signal instability. A linear interaction is more robust across diverse market conditions.
2. **Transitioned from EMA(40) to a faster DECAYLINEAR(20) for signal smoothing.** — The previous smoothing was too restrictive, leading to an autocorrelation near 1.0. A shorter decay linear window allows for more rapid responsiveness to fresh alpha signals without the lag inherent in simple moving averages.

