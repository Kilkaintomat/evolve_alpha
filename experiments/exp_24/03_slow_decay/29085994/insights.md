# Factor `29085994` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`387ab1af`; explore=`cb295ab5`; inspirations=`9739acdd`, `f7f7e417`

## Why this mutation
I have replaced the return-based skewness mechanism with an institutional liquidity flow signal (VWAP-Close deviation) to reduce correlation crowding and capture institutional behavior. By incorporating the Parkinson range for volatility scaling and a decay-weighted transformation, I aim to improve both the signal-to-noise ratio and the turnover penalty profile.

## Insights used
- [strategy_mutation][beneficial][high]: The current mechanism is a basic count of up-days, which is a momentum-style proxy. Replace this with a price-volume interaction (e.g., VWAP-close deviation) to improve style_max_corr and reduce correlation crowding.
- [mechanism_expansion][beneficial][high]: Current signal relies solely on close prices. Incorporate high/low range-based volatility (Parkinson) to scale the signal, dynamically reducing weights for high-volatility, lower-confidence regimes.
- [strategy_mutation][beneficial][medium]: The turnover regularizer is high (0.220) due to signal density. Use a decay-weighted transformation (DECAYLINEAR) of the count factor to smooth entries and reduce the annual turnover penalty.

## Concrete changes from the parent
1. **Implemented VWAP-close deviation signal scaled by Parkinson volatility.** — Moving from return-based anomalies to price-volume interactions (VWAP vs Close) captures institutional liquidity pressure, which is less crowded than standard momentum. Scaling by the Parkinson range allows the signal to discount high-volatility regimes where price execution is unreliable.
2. **Applied DECAYLINEAR smoothing to the final signal.** — The turnver penalty was a significant fitness drag. Applying DECAYLINEAR acts as a low-pass temporal filter, increasing the persistence (autocorrelation) of the signal, reducing churn, and lowering the total annual turnover.

