# Factor `aea2fd41` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`65233e62`; explore=`e8af3053`; inspirations=`64e7c772`, `c064357a`

## Why this mutation
The previous momentum and simple volume factors were plagued by high autocorrelation and style-crowding. By focusing on the structural interplay between price-volume divergence (VWAP vs close) and abnormal turnover volatility, we create a more robust microstructure-based alpha that is decorrelated from standard momentum trends.

## Insights used
- Introduce a cross-sectional liquidity anomaly.
- The current mechanism is a MACD-style momentum derivative (style_max_corr=0.738). The high autocorr(0.986) indicates extreme stickiness, contributing to high turnover costs. Replace MACD with non-price metrics like liquidity or microstructure.
- Introduce a volatility-scaling layer or cap factor values based on trailing daily range to dampen extreme position swings.

## Concrete changes from the parent
1. **Implemented a microstructure-based divergence alpha using the ratio of closing prices to volume-weighted average prices.** — Moving away from momentum towards the price-VWAP spread captures intraday execution frictions and institutional footprint, reducing overlap with style-crowded momentum factors.
2. **Added a volatility-scaling filter using the rolling Parkinson range to normalize against extreme regime-driven swings.** — Scaling by the high-low range dampens signal noise during high-volatility episodes, improving the Martin ratio and reducing drawdown risk.

