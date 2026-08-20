# Factor `4a667c2a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a88b33be`; explore=`2f211336`; inspirations=`197ef987`, `065880c8`

## Why this mutation
This mutation preserves the successful residual momentum and gap-alpha components while introducing a more robust microstructure mechanism. By replacing the overly simplistic FX-vol adjustment with cross-sectional liquidity and vol-of-vol filters, we aim to address the poor Martin recency and reduce reliance on saturated style factors.

## Insights used
- performance_bottleneck
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Integrated an idiosyncratic liquidity-beta filter to replace the global FX-volatility regime adjustment.** — The global FX volatility adjustment lacked sufficient cross-sectional granularity. Using a liquidity-beta filter (correlation of individual turnover with market-wide liquidity shocks) targets structural microstructure frictions, improving the factor's alignment with liquidity-driven anomalies.
2. **Replaced the Parkinson-range EMA with a Corwin-Schultz spread estimator to better capture daily microstructure friction.** — Corwin-Schultz spread estimators are more theoretically sound for capturing transaction costs and microstructure-driven reversals than simple Parkinson-range EMAs, which are prone to noise in high-volatility regimes.

