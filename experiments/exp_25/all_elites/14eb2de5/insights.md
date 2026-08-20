# Factor `14eb2de5` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`3e304395`; explore=`3f7be14a`; inspirations=`385deddd`, `d7390f6d`

## Why this mutation
The previous momentum-based mechanism was suffering from high turnover and style crowding. This new mechanism implements a VWAP-deviation liquidity model combined with a microstructure-volatility adjustment to capture price-impact anomalies uncorrelated with standard momentum.

## Insights used
- The current factor relies on simple return-volume interaction. Implement a 'VWAP pressure' mechanism (close/vwap - 1) which captures microstructure leakage and is distinct from the saturated residual-momentum style (style_max_corr 0.183).
- Signal turnover (54.3) is too high for the current logic, leading to a significant turnover penalty (0.136). Increase EMA window or apply stronger smoothing to force a lower-churn ranking (autocorr target > 0.9).
- Incorporate macro-context by multiplying the price trend by the recent trend of USDRUB or Brent. Linking stock performance to exogenous commodity shocks can differentiate this from pure momentum clones.

## Concrete changes from the parent
1. **Replaced price-return momentum with a VWAP pressure factor defined as (close / vwap - 1).** — VWAP pressure captures microstructure liquidity leakages that are fundamentally distinct from pure price momentum, helping to lower style correlation.
2. **Added a 60-bar EMA smoothing layer to the factor and incorporated a USDRUB regime-trend interaction.** — Smoothing reduces signal turnover to meet the 0.9 autocorrelation target, while the USDRUB multiplier adds macro-conditioned regime sensitivity to improve Sharpe.

