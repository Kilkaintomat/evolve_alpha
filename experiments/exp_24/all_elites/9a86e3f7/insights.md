# Factor `9a86e3f7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`526c8d38`; explore=`b6f24fdf`; inspirations=`b965ddc5`, `a6b394ac`

## Why this mutation
This mutation preserves the structural strengths of VWAP-close divergence and liquidity frictions while introducing a robust Parkinson-vol adjustment and overnight-gap signal to better capture intraday and overnight regimes. By increasing the decay weights for long-term consistency and tightening the volatility-scaling clipping, we reduce noise and turnover while enhancing signal sensitivity to high-conviction macro contexts.

## Insights used
- strategy_mutation[beneficial][medium]
- new_mechanism[beneficial][high]
- threshold_tuning[fragile][low]

## Concrete changes from the parent
1. **Introduced a volatility-adjusted overnight gap signal scaled by Parkinson-range consistency.** — Overnight gaps often decouple from intraday trends; scaling this signal by volatility consistency prevents noisy gaps from dominating the alpha, making the mechanism more robust across regimes.
2. **Applied tighter clipping on Parkinson volatility (0.5, 5.0) and reduced the dampener sensitivity.** — Previous broad clipping (1, 10) allowed extreme outliers to destroy signal quality. Tighter limits ensure that the volatility normalization denominator remains stable and predictive.
3. **Increased DECAYLINEAR windows for signal synthesis to 120/240 days.** — Longer-term decay reduces excessive signal churn and helps focus the alpha on persistent structural inefficiencies rather than noise, directly tackling the high turnover regularizer penalty.

