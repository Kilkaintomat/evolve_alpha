# Factor `d22adfcc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`33b7e603`; explore=`3a6eded2`; inspirations=`921a1e7b`, `8f7f325a`

## Why this mutation
This mutation preserves the structural strengths of the structural beta-residual alpha mechanism while applying targeted improvements to address the high turnover regularizer and inconsistent Martin ratio. By softening the regime mask and introducing an intraday gap factor, the model gains microstructure awareness and better responsiveness to regime transitions.

## Insights used
- turnover_optimization
- mechanism_expansion
- risk_management

## Concrete changes from the parent
1. **Replaced the rigid tanh(5.0) regime filter with a smoother tanh(2.0) function to allow for nuanced regime shifts.** — High tanh coefficients create binary regime switches that can cause excessive turnover during transitions; softening this allows for a continuous, adaptive participation mechanism.
2. **Integrated an overnight gap factor (ln(Open/PrevClose)) as a new alpha component.** — Microstructure gaps often contain information regarding investor sentiment and liquidity shocks that are not captured in daily residual returns, improving signal diversity.
3. **Added inverse 60-day TS_STD as a volatility-scaling term to the final raw signal.** — This penalizes high-volatility periods, which directly addresses the poor Martin ratio by reducing exposure during unstable, high-drawdown market regimes.

