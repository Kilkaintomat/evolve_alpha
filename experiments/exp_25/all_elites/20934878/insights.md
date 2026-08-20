# Factor `20934878` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3e6f36fe`; explore=`4d52d89c`; inspirations=`98ee55d0`, `4eecc7f6`

## Why this mutation
This modification replaces the noisy, slow-moving price reversal logic with a more resilient momentum-based approach that incorporates Parkinson volatility normalization and liquidity-adjusted microstructure pressure. By utilizing volume-weighted price pressure, we create a more persistent signal that is less vulnerable to the high turnover costs and lag observed in the parent.

## Insights used
- strategy_mutation
- threshold_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced pure return-based reversal with a composite mechanism using Parkinson volatility normalization and volume-weighted price pressure (VWAP/adj_close).** — Parkinson volatility captures intraday range risk more effectively than return variance, while VWAP deviation provides a microstructure-informed look at price pressure; this improves signal-to-noise for cross-sectional ranking.
2. **Introduced a liquidity-adjusted volume-price interaction term.** — Integrating turnover with price-volume trend correlations filters for higher-conviction, more liquid price moves and reduces reliance on noisy price-only inputs.

