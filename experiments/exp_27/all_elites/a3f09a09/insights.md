# Factor `a3f09a09` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8865a0be`; explore=`45f1e0d9`; inspirations=`598c0f6a`, `59ef498c`

## Why this mutation
The current mechanism is style-heavy (momentum-like) and suffers from high persistence; I am introducing a relative-turnover interaction to capture abnormal volume shocks and shortening the decay window to improve flexibility and reduce autocorrelation. This strategy combines the proven liquidity-weighting approach with a more dynamic, shock-based mechanism to diversify away from simple price momentum.

## Insights used
- [strategy_mutation][beneficial][medium]
- [threshold_tuning][rigid][medium]
- [strategy_mutation][neutral][high]

## Concrete changes from the parent
1. **Replaced static liquidity weighting with a relative turnover shock measure (turnover / 20-day moving average).** — Static log-volume weighting biases the signal toward large caps regardless of current liquidity regimes. A relative turnover measure identifies abnormal volume spikes, which are more indicative of structural information flow, and should improve the factor's diversification away from raw momentum.
2. **Reduced the DECAYLINEAR window from 63 to 30 bars.** — High persistence (autocorr 0.968) suggests the factor is too slow to react to recent market microstructure changes. A 30-bar window provides a better balance between signal stability and responsiveness, helping to reduce autocorrelation and improve rank-ICIR in regime shifts.

