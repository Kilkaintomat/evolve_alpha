# Factor `286de1bf` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0cdffd80`; explore=`2ab1da82`; inspirations=`d6dca84c`, `fa22de3e`

## Why this mutation
This model blends proven microstructure signaling (Corwin-Schultz spread) with a robust liquidity-normalization layer to dampen the extreme turnover seen in high-churn predecessors. By introducing a decay-linear smoothing function and replacing volatile raw-price inputs with normalized cross-sectional ranks, we expect lower turnover-induced drag and increased signal persistence.

## Insights used
- [strategy_mutation][harmful][high]: The factor has excessive signal turnover (272.5) leading to a high turnover regularizer (0.681). Introduce a smoother or decay component to the final output to reduce churn.
- [threshold_tuning][fragile][medium]: The use of RANK(v) on raw volume produces noisy signals. Apply a log transformation to volume or use relative volume (volume / TS_MEAN(volume, 20)) to normalize extremes.
- [policy_bias_optimization][beneficial][medium]: The 2-day delay in current HL rank contributes to low information decay (3.5 bars). Incorporate a 5-20 day moving average of the component to increase signal persistence.

## Concrete changes from the parent
1. **Replaced high-churn raw liquidity metrics with a smoothed Cross-Sectional Ranking (CSR) of relative volatility.** — High churn is often a result of noisy, raw inputs. By normalizing volume relative to its 20-day mean and incorporating a decay-linear smoothing function, we stabilize the factor output.
2. **Incorporated a Corwin-Schultz spread proxy to capture liquidity-based reversal and structural microstructure anomalies.** — Replacing volatile raw price differences improves the signal-to-noise ratio in the cross-section, reducing the reliance on unstable price-spread components.

