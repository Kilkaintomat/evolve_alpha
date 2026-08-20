# Factor `f05e4f40` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`09fdd0f5`; explore=`6e4625ec`; inspirations=`7d7e9a87`, `82b0e68f`

## Why this mutation
This model harmonizes a novel, low-style-correlation trend-linearity signal (RSQUARE_T) with liquidity-contextual refinement and turnover-constraining smoothing. By introducing beta-residualization and volume-normalization, we preserve the originality of the trend mechanism while addressing the volatility and turnover penalties detected in the lineage analysis.

## Insights used
- [strategy_mutation][beneficial][high]: Residualize the trend signal: the current factor doesn't account for market beta.
- [turnover_reduction][fragile][high]: Factor_autocorr_raw (0.786) is too low... Incorporate DECAYLINEAR or SMOOTHing to stabilize the ranking.
- [mechanism_shift][beneficial][high]: The current linear trend factor neglects price-volume interplay. Introduce VWAP or turnover-based conditioning.

## Concrete changes from the parent
1. **Integrated market-residualization into the trend signal using beta-adjustment.** — Residualizing against the market return (mkt_ret) isolates stock-specific linearity, improving the beta-neutral fitness metrics and ensuring the factor captures unique alpha rather than market beta exposure.
2. **Combined RSQUARE_T with a liquidity-conditioned turnover penalty and DECAYLINEAR smoothing.** — Applying a 60-bar DECAYLINEAR filter stabilizes the signal ranking (reducing turnover), while dividing by volume-based turnover metrics accounts for liquidity frictions, as suggested by the low-style-correlation lineage.

