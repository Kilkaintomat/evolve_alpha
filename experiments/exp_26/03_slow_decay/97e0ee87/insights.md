# Factor `97e0ee87` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a76e32d1`; explore=`26a44490`; inspirations=`3549d991`, `0a9d938d`

## Why this mutation
Combining insights from both parents, this mechanism integrates price-volume interplay (VWAP-close ratio) with a longer-term memory (60-day window) to dampen turnover while maintaining signal persistence. By replacing a purely reactive price-rank signal with a microstructure-pressure feature, we shift from high-churn reversal to a more robust, liquidity-informed trend indicator.

## Insights used
- [strategy_mutation][harmful][high]: The current volatility-based mechanism (TS_STD/close) correlates too strongly with existing volatility factors.
- [strategy_mutation][fragile][high]: The ic_decay_horizon_raw is 1.0, suggesting very limited predictive persistence. Integrate a multi-window feature.
- [mechanism_expansion][beneficial][high]: The factor relies on price alone. Introduce relative volume or price-volume interplay like VWAP-to-close ratio.

## Concrete changes from the parent
1. **Implemented a VWAP-based microstructure pressure signal using the ratio of close price to rolling VWAP.** — VWAP-to-close ratios capture buying/selling pressure imbalances that price-only signals miss. This helps identify exhaustion or accumulation patterns that persist longer than simple price reversals.
2. **Incorporated 60-day rolling normalization to reduce turnover and align with market structural timeframes.** — Expanding the window from 5-20 days to 60 days reduces noise and excessive turnover, helping achieve the target autocorrelation profiles while capturing more stable alpha.

