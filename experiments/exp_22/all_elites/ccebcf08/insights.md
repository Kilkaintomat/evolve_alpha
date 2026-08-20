# Factor `ccebcf08` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ccd713a0`; explore=`61d23862`; inspirations=`c1e1f625`, `216a4d6e`

## Why this mutation
The mutation combines the microstructure-insights of Parent 2 (open/volume interaction) with smoothing and liquidity-conditioning suggested by the insights. By introducing a decay-weighted liquidity interaction and smoothing the high-frequency reversal component, we aim to address the turnover penalty and low IC decay while moving away from the oversaturated momentum family.

## Insights used
- mechanism_oversaturation
- turnover_regularization
- strategy_mutation

## Concrete changes from the parent
1. **Introduced a liquidity-conditioned reversal mechanism by interacting a volatility-normalized reversal signal with an inverse turnover ratio.** — Conditioning reversal on liquidity helps filter signals where price moves may be noisy due to low trading activity, improving sustainability and reducing the turnover regularizer penalty.
2. **Applied DECAYLINEAR smoothing to the final factor output.** — High raw turnover was identified as a primary performance drag; smoothing the signal reduces the rank churn and effectively lowers the annual turnover regularizer.

