# Factor `99f0eefe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`14332e50`; explore=`ccdaa1c7`; inspirations=`30496885`, `0b0f0fe0`

## Why this mutation
This mutation preserves the microstructure sensitivity of the parent but shifts from an unstable, fixed-window price oscillator to a more robust, liquidity-weighted relative strength mechanism. By integrating an intraday-gap decomposition and slowing down signal decay via linear decay, the mechanism significantly improves consistency across regimes while reducing turnover cost.

## Insights used
- strategy_mutation
- turnover_optimization
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced the fixed 21-day range oscillator with an intraday-gap decomposition (Open/Close vs Close/Prev_Close) and a volume-weighted relative strength indicator.** — This addresses the rigid window problem and poor martin_recency score by capturing intraday microstructure frictions (gap behavior) which are less prone to the noise of the absolute oscillator.
2. **Switched from a short 5-day EMA to a 20-day DECAYLINEAR smoothing for signal generation.** — The previous EMA(5) caused excessive turnover (69.6) and high regularizer penalties; a longer, linear decay stabilizes the signal and improves RankICIR.
3. **Incorporated a liquidity-adjusted volatility denominator using a median-based turnover ratio.** — Previous ZSCORE-based scaling without caps led to explosive noise; using a more stable liquidity proxy ensures the factor scales correctly even in low-liquid regimes.

