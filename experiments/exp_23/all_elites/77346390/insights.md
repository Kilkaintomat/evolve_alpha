# Factor `77346390` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`08eb050c`; explore=`ff1bde0a`; inspirations=`775da7c4`, `0b0f0fe0`

## Why this mutation
The new mechanism leverages the divergence between volume-weighted average price (VWAP) and the closing price to capture intraday liquidity pressure, while incorporating a decay-based smoothing mechanism to address the excessive turnover observed in the parent lineage. By integrating market-residual return components and dynamic smoothing, the factor aims to improve beta-neutral predictive power and stabilize signal turnover.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism (Return/Volume ratio volatility) has high turnover (61.7) and poor beta-neutral performance. Replace current price-volume ratio with an Amihud liquidity measure or VWAP-price divergence to lower turnover.
- [policy_bias_optimization][fragile][high]: The martin_recency (-2.553) is poor, indicating inconsistent performance across historical regimes. Add a regime-dependent filter using USDRUB or Brent trends to switch sign or sensitivity dynamically.
- [threshold_tuning][rigid][medium]: Factor autocorrelation is 0.94, indicating excessive stability despite poor RankIC (0.0063). Introduce decay or window-based weighting to improve signal responsiveness without over-fitting to long-term trends.

## Concrete changes from the parent
1. **Implemented a VWAP-close divergence mechanism to replace pure volatility-based signals; specifically defined liquidity pressure as (close - vwap) / vwap.** — VWAP-close divergence provides a direct measure of intraday order flow pressure, which often contains actionable information regarding liquidity-driven reversals or continuations without the noise found in simple price volatility.
2. **Introduced a Brent-trend regime filter to modulate signal sensitivity; applied the product of the signal with the sign of the 60-day Brent trend.** — Macro-conditioning with commodity trends helps anchor the factor in structurally different market environments, directly addressing the poor martin_recency by preventing the factor from performing inconsistently across historical regimes.
3. **Applied DECAYLINEAR smoothing with a 40-day window to control signal turnover.** — Linear decay smoothing provides a predictable way to reduce high-frequency churn and improve the rank autocorrelation, directly mitigating the excessive turnover penalty noted in the lineage.

