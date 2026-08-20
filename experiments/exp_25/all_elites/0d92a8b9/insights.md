# Factor `0d92a8b9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a72fdc76`; explore=`62ab01e9`; inspirations=`0b6eb808`, `92876d1c`

## Why this mutation
This mutation preserves the robust abnormal volume signal while replacing the noisy mean-reversion logic with a Parkinson-based range-volatility component. By integrating a non-linear interaction between liquidity and volatility, we aim to capture regime-dependent microstructure alpha while improving the signal's information decay horizon.

## Insights used
- [alpha_interaction][fragile][medium]
- [logic_mutation][beneficial][high]
- [information_decay][harmful][high]

## Concrete changes from the parent
1. **Replaced return-based mean-reversion with Parkinson volatility relative to a 60-day EMA.** — Return-based mean reversion is prone to noise and regime-dependent slippage; Parkinson volatility captures structural risk premia which are more persistent and distinct from price momentum.
2. **Introduced a non-linear interaction between liquidity (abnormal volume) and volatility (Parkinson) using exponentiation.** — Linear combinations often fail to capture the high-convexity shocks in liquidity; using signed power allows for more aggressive tail-signal weighting while maintaining signal stability.
3. **Increased the smoothing window of the final alpha to 40 days using DECAYLINEAR.** — To combat the short ic_decay_horizon of 3.1, a slightly longer decay window enforces a more robust information horizon that survives the T+1 execution lag better.

