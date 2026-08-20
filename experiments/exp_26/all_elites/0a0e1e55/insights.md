# Factor `0a0e1e55` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`95e5bf42`; explore=`a4bf7b6a`; inspirations=`cc92a648`, `8fe34191`

## Why this mutation
I integrated a volume-price interaction mechanism (Close/VWAP ratio) to reduce style correlation with pure momentum while enhancing sensitivity to intraday microstructure frictions, as suggested by the insights. I replaced the brittle, high-correlation price slope with a robust liquidity-conditioned momentum signal, utilizing a Z-score normalization for cross-sectional stability and incorporating macro-conditioning via USDRUB trends to improve regime-consistent performance.

## Insights used
- [mechanism_mutation][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced pure price-slope momentum with a volume-weighted, microstructure-aware signal; specifically, combined price-to-VWAP deviation with abnormal trading volume.** — Pure momentum (like pure slope) is highly correlated with style anchors; interacting price discrepancies with volume intensity captures institutional flow or exhaustion, which diversifies the mechanism and lowers style correlation.
2. **Introduced a macro-conditioning multiplicative filter using the recent trend of USDRUB; specifically, multiplying the signal by the sign or intensity of USDRUB changes over a rolling window.** — The MOEX environment is sensitive to currency risks; conditioning alpha on local macro trends helps the factor adapt to regime shifts, improving consistency during periods of currency volatility.

