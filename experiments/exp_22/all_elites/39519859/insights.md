# Factor `39519859` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b4a4e35f`; explore=`a4c7a7ce`; inspirations=`ce84ef55`, `6437c33f`

## Why this mutation
The mutation improves signal stability by replacing the noisy 20-day volatility denominator with a 128-day range-based volatility metric and introduces an intraday-gap intensity factor to capture microstructure information. These changes directly address the identified weaknesses in regime-consistency and information decay while maintaining the liquidity-aware mechanism.

## Insights used
- turnover_optimization
- parameter_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced short-term standard deviation with a 128-day Parkinson-range volatility estimator for the denominator.** — Expanding the lookback of the volatility normalization to 128 days reduces sensitivity to noise, creating a more stable cross-sectional denominator that persists better across different market regimes.
2. **Integrated an intraday gap-intensity signal ( (open - close.shift(1)) / close.shift(1) ).** — Overnight gaps provide a distinct alpha source compared to full-day momentum, helping to explain information that is currently missed by the volume-price flow mechanism.
3. **Applied decaying weighted averages to the factor inputs.** — Using a decaying average on the raw signals reduces sensitivity to single-day extreme values, lowering total signal turnover and improving RankIC consistency.

