# Factor `37b09d25` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fdca5b97`; explore=`908c3363`; inspirations=`5b023ca6`, `b35abf8d`

## Why this mutation
I integrated macro-contextual regime conditioning by multiplying the microstructure signal with the rolling trend of USDRUB and utilized DECAYLINEAR to improve information decay compared to simple EMA. These changes address the low IC t-stat and high turnover by providing structural regime filters and more responsive, decay-weighted signals.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [strategy_mutation]

## Concrete changes from the parent
1. **Introduced macro-regime conditioning by applying a rolling trend filter based on the USDRUB exchange rate.** — Adding macro factors helps differentiate alpha in changing volatility regimes, providing a structural reason for signal performance beyond price patterns.
2. **Replaced standard EMA smoothing with DECAYLINEAR for the final factor construction.** — DECAYLINEAR provides a more responsive weight profile for recent information compared to the flat decay of EMA, balancing signal freshness with the turnover regularizer.
3. **Integrated Parkinson range (high-low) relative volatility scaling to normalize microstructure pressure signals.** — Scaling by the Parkinson range (high-low) adjusts the pressure component for volatility-induced noise, improving RankIC by suppressing signal in high-volatility, low-information environments.

