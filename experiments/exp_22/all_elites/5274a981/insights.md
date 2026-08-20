# Factor `5274a981` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`170fdc57`; explore=`1322845a`; inspirations=`6d9182ad`, `0187c9dd`

## Why this mutation
I have stabilized the factor by addressing the turnover issue through increased EMA smoothing and replaced the brittle Parkinson volatility dampener with a more robust multiplicative rank-based volatility scaling. Additionally, I introduced a BRENT oil trend component to capture idiosyncratic macro info, enhancing diversification beyond FX-only regimes.

## Insights used
- strategy_mutation
- threshold_tuning
- policy_bias_optimization

## Concrete changes from the parent
1. **Increased EMA lookback windows from 60/120 to 120/252 days for trend and gap signals.** — Higher smoothing windows reduce high-frequency noise and signal churn, targeting lower turnover and higher consistency, directly addressing the fitness penalty from signal_turnover_ann.
2. **Replaced the Parkinson volatility dampener with a rank-normalized multiplicative volatility scaler.** — Replacing a complex denominator with a rank-based multiplier prevents the signal from exploding in high-volatility regimes and produces a more stable cross-sectional ordering.
3. **Added a 60-day BRENT oil trend component to the macro-conditioning suite.** — BRENT oil prices are a key driver for many MOEX constituents; adding this context diversifies the alpha beyond USDRUB trends, reducing correlation with pure FX factors.

