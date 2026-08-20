# Factor `12af997a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d943fb69`; explore=`f2e7b58b`; inspirations=`b835550b`, `90e9050d`

## Why this mutation
I am synthesizing the high-alpha potential of microstructure signals (Corwin-Schultz spread, VWAP deviation) with a more robust, low-turnover decay framework. By replacing high-frequency price gap noise with volume-weighted microstructure features and applying a 40-bar decay, I aim to stabilize the signal and improve the RankIC decay horizon, moving away from high-turnover patterns that plagued Parent 2.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][fragile][high]

## Concrete changes from the parent
1. **Replaced high-turnover gap-based signals with a microstructure-weighted combination of Corwin-Schultz spread and VWAP-price ratio.** — High turnover is a direct fitness killer; microstructure signals like Corwin-Schultz (high-low spread) and VWAP pressure offer more stable, intraday-informed pricing signals that are less susceptible to daily open-close noise.
2. **Introduced volatility normalization and a 40-bar DECAYLINEAR to smooth the cross-sectional ranking.** — Volatility-normalizing the signal prevents high-vol stocks from dominating the ranking, and the 40-bar decay directly addresses the need for lower signal churn, improving the RankIC decay horizon compared to the previous high-turnover parent.

