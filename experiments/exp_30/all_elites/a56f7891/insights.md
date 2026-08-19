# Factor `a56f7891` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`57690192`; explore=`958ea781`; inspirations=`62137944`, `ebbd9cde`

## Why this mutation
The current factor suffers from extreme signal turnover and low information persistence due to high-frequency macro conditioning. By shifting from a noisy 60-bar Amihud trend to a multi-day volume-weighted price discovery mechanism (VWAP-Close divergence), and applying a 180-bar smoothing decay, we transform the factor into a stable, structural alpha that captures microstructure mean-reversion without the high-churn macro dependency.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover is excessive (714.0 ann). The macro trend logic causes high-frequency churning. Mutate to a slower, decay-based mechanism using DECAYLINEAR or EMA to reduce signal turnover.
- [strategy_mutation][harmful][high]: The RankIC is near-zero (-0.0001). The current mechanism is ineffective at predicting forward returns. Incorporate volume-price interplay, such as VWAP-Close divergence, to capture microstructure-driven price discovery.
- [strategy_mutation][harmful][high]: The decay horizon is extremely short (1 bar). The alpha is not persisting across the execution lag. Shift to a multi-day momentum or mean-reversion logic to improve the information decay profile.

## Concrete changes from the parent
1. **Replaced high-frequency macro-conditioned Amihud measure with a volume-price interplay metric: (Close / VWAP) - 1.** — High-frequency macro-trending signals (USDRUB) introduced excessive noise and churn. Using VWAP-divergence captures persistent intraday institutional pressure, which provides a more robust, stable signal for mean-reversion.
2. **Increased signal persistence by replacing short-term logic with 180-bar DECAYLINEAR smoothing.** — The previous decay horizon was effectively 1 bar, causing high turnover and sensitivity to noise. A longer 180-bar horizon forces the factor to capture persistent structural trends rather than noise, significantly reducing the turnover penalty.

