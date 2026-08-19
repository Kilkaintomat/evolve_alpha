# Factor `0ae380cc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63cc1482`; explore=`a9afc4a3`; inspirations=`88afc093`, `6fdaac26`

## Why this mutation
The existing strategy suffers from high turnover and signal noise due to the volatile overnight gap ratio. I am introducing a volatility-normalized, macro-conditioned mechanism that incorporates liquidity filtering to ensure signal robustness and reduce churn.

## Insights used
- [turnover_regularization]fragile(high): Signal turnover is excessive (296.8) relative to rank autocorrelation (0.992).
- [strategy_mutation]beneficial(medium): Incorporate turnover ratio or Amihud liquidity measure as a filter or multiplier.
- [strategy_mutation]beneficial(medium): Introduce a macro-tilt component (e.g., interaction with USDRUB moves) to filter regimes.

## Concrete changes from the parent
1. **Introduced a volatility-normalized overnight gap signal with liquidity-based weighting; specifically replaced the raw gap-to-vol ratio with a Z-scored signal weighted by inverse Amihud liquidity.** — Normalizing the signal using cross-sectional Z-scoring and liquidity-weighting reduces the impact of low-liquidity outliers and stabilizes the alpha, directly addressing the excessive signal turnover observed in previous iterations.
2. **Added a macro-regime interaction term using 60-bar USDRUB trend; multiplied the intraday signal by the trailing 60-bar correlation of stock returns to FX.** — Integrating macro-conditioning allows the signal to adapt to FX-driven market regimes, which helps in filtering out firm-specific signals that are likely noise in periods of high currency volatility.

