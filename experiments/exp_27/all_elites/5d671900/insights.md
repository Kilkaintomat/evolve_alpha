# Factor `5d671900` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`def4d358`; explore=`2f981698`; inspirations=`6ce2197e`, `b3d8170a`

## Why this mutation
I am combining the microstructure signal from the high-performing parent with the recency-based anomaly logic of the exploration parent, applying non-linear normalization and macro-regime conditioning to differentiate the factor. This addresses the high style correlation and signal turnover found in previous iterations while leveraging robust price-volume features.

## Insights used
- [strategy_mutation][beneficial][high]: Incorporate overnight gap behavior conditional on the previous day's market return (mkt_ret).
- [microstructure_logic][beneficial][medium]: The price_pressure (c/vwap - 1) is a strong signal. Consider adding a volatility-adjusted version.
- [mechanism_mutation][harmful][high]: Current mechanism (IMAX on high over 30 days) is a style clone (style_max_corr=0.802). Replace with a microstructure-based signal.

## Concrete changes from the parent
1. **Synthesized a new microstructure-volatility composite signal by combining VWAP pressure with overnight gap returns, normalized by volatility.** — This reduces reliance on static price patterns, introducing dynamic microstructure sensitivity that improves information ratio and reduces style correlation.
2. **Implemented macro-regime conditioning of the overnight gap using the trailing trend of the market return (mkt_ret).** — Conditioning the overnight signal on broader market trends stabilizes performance across regimes, preventing the factor from being purely beta-dependent.
3. **Replaced the raw high-max signal with a ZSCORE and volatility-adjusted pressure index.** — This addresses the style-correlation issue of the parent while ensuring the turnover remains manageable through volatility-based signal scaling.

