# Factor `dfd77f5a` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`a1ef608a`; explore=`cb7f027f`; inspirations=`bee5edcc`, `38133570`

## Why this mutation
The current factor suffers from high turnover and inconsistent risk-adjusted performance. I am refining the signal by harmonizing lookback windows for momentum and liquidity-gating components, and introducing a volatility-stable scaling mechanism to improve Martin recency and reduce turnover costs.

## Insights used
- Factor turnover (134.5) is too high, leading to excessive turnover costs (0.336). The mechanism needs to lengthen the information horizon beyond 15 bars to lower churn.
- The trend signal uses DECAYLINEAR(120), but the micro-signal uses short-term rolling mean. Divergence creates high-frequency noise; harmonize the windows to stabilize ranking.

## Concrete changes from the parent
1. **Harmonized lookback windows for micro-reversion and momentum components, specifically aligning microstructure filters to a 60-bar decay.** — Reducing the disparity between the signal's fast and slow components prevents high-frequency noise and stabilizes the alpha signal, which is critical for reducing turnover in the beta-neutral book.
2. **Implemented adaptive liquidity-beta scaling by integrating a 60-day turnover regime filter.** — Normalizing the reversion signal by the prevailing liquidity regime ensures that the factor does not chase noise in low-liquidity environments, directly improving risk-adjusted returns and signal consistency.

