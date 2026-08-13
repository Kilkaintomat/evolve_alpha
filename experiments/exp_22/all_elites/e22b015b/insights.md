# Factor `e22b015b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ca523ac7`; explore=`069fda4a`; inspirations=`4adcf804`, `ab3cc281`

## Why this mutation
I replaced the high-churn price delta mechanism with a volume-weighted price pressure metric (Close vs VWAP) which is known to capture institutional liquidity flow, and introduced a macro-regime conditioning factor by interacting this signal with the USDRUB trend. This shifts the factor away from redundant momentum clones and toward an microstructure-aware, regime-dependent mechanism, addressing both the signal churn and the style correlation issues.

## Insights used
- mechanism_expansion
- strategy_mutation
- style_diversification

## Concrete changes from the parent
1. **Implemented a volume-weighted price pressure indicator using (Close - VWAP) / VWAP to measure institutional order flow imbalance.** — Price-volume interaction metrics are more robust against style crowding than simple momentum measures and better capture liquidity-driven microstructure anomalies.
2. **Conditioned the microstructure signal on the USDRUB trend using a rolling correlation or delta interaction.** — Exogenous macro-dependency allows the factor to flip or scale based on market regimes, which is critical for idiosyncratic return separation in the MOEX environment.

