# Factor `249ab333` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9cc1c4dd`; explore=`3922b5de`; inspirations=`adc74e75`, `8d1469c7`

## Why this mutation
The existing momentum factor exhibits high style correlation (0.837) and excessive signal turnover. I am replacing the standard price momentum with an Amihud-based liquidity shock mechanism and range-based Parkinson volatility to create a structurally distinct, lower-turnover alpha signal.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][beneficial][medium]
- [microstructure_expansion][neutral][high]

## Concrete changes from the parent
1. **Replaced price momentum with an Amihud-style illiquidity shock factor, calculated as the ratio of absolute returns to ruble volume.** — Standard momentum is a style clone and often high-churn. Moving to a liquidity-based anomaly targets structural microstructure alpha, which is less crowded and offers better style diversification.
2. **Integrated Parkinson range volatility as the signal normalizer instead of standard return volatility.** — Parkinson range volatility incorporates intraday high/low data, providing a more stable and informative measure of volatility than simple return-based standard deviation, helping reduce signal noise.
3. **Applied a 20-day EMA to the final factor to enforce persistence and reduce unnecessary annual turnover.** — High churn degrades net performance via the turnover regularizer. Smoothing the signal with EMA forces longer holding periods, which aligns better with the long-term information horizon of microstructure anomalies.

