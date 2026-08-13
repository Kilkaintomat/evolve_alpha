# Factor `1bf46637` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`900f0de6`; explore=`a39b3294`; inspirations=`eaff599d`, `abbe9ffa`

## Why this mutation
I am introducing a regime-switching mechanism by multiplying the alpha by the sign of the recent macro trend (USDRUB), which aims to solve the inconsistent performance across time blocks (improving Martin ratio). Simultaneously, I am replacing the constant liquidity normalizer with a rolling median to better adapt to shifting microstructure environments, while reducing the smoothing window to regain sensitivity to alpha decay.

## Insights used
- Martin_recency is negative (-1.570), indicating inconsistent performance across time blocks. Introduce a regime-switching logic by multiplying signals by the sign of past macro trends (e.g., USDRUB or RUONIA).
- Amihud liquidity (micro_signal) is a strong candidate for expansion. Replace constant 1e-6 with a rolling median value to better normalize turnover shocks across different liquidity regimes.
- Turnover regularizer is high (signal_turnover_ann=44.0). The current DECAYLINEAR(20) is too slow for the alpha decay, resulting in high churn relative to signal persistence. Reduce DECAYLINEAR window to 5-10.

## Concrete changes from the parent
1. **Implemented a regime-aware alpha multiplier using the sign of the 60-day USDRUB trend.** — This allows the alpha signal to adapt its directionality based on the exogenous macro environment, which directly addresses the historical performance inconsistency identified in the Martin_recency metric.
2. **Replaced static liquidity constant with a rolling 60-day median for Amihud normalization.** — Static scaling factors fail when the market's total liquidity environment shifts; using a rolling median ensures that the illiquidity signal remains cross-sectionally stable regardless of broader market conditions.
3. **Reduced DECAYLINEAR smoothing window from 20 to 10 days.** — A smaller window increases the factor's sensitivity to recent information, which helps capture alpha before it decays, balancing the trade-off between signal turnover and predictive horizon.

