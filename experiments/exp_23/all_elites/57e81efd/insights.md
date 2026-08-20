# Factor `57e81efd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f145e0c5`; explore=`ff58441d`; inspirations=`e6e8cf89`, `c91978df`

## Why this mutation
The mutation introduces a microstructure-aware liquidity measure (Corwin-Schultz spread proxy) to replace Parkinson-based volatility, aiming to reduce style correlation with existing momentum factors. It also incorporates a regime-dependent USDRUB volatility-scaling mechanism to stabilize signal performance during high-transition periods, addressing the poor recency-weighted Martin ratio.

## Insights used
- [strategy_mutation][neutral][medium]: The Parkinson-based range_inv and liq_risk mechanism shows moderate style correlation (0.509). Replace Parkinson with Corwin-Schultz spread proxy (high/low ratio) to better capture microstructure-based liquidity anomalies.
- [strategy_mutation][beneficial][medium]: Regime modulation by USDRUB trend shows potential but might be noisy. Introduce a volatility-scaling term to the USD_trend (e.g., RANK(usd_trend) / TS_STD(usdrub, 252)) to dampen impact during low-FX volatility regimes.

## Concrete changes from the parent
1. **Replaced Parkinson volatility estimator with a Corwin-Schultz-like spread proxy (log(high/low)^2) to better capture intraday liquidity friction.** — Parkinson range is a high-level volatility proxy; Corwin-Schultz variants are known to map more directly to liquidity anomalies, helping reduce style correlation with pure volatility factors.
2. **Implemented volatility-aware regime modulation using USDRUB trend, scaled by the inverse of its 252-day standard deviation.** — This stabilizes the macro-tilt mechanism, preventing the influence of FX trends from inflating signal noise during periods of low currency volatility.

