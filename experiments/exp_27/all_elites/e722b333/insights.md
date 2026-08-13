# Factor `e722b333` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`5435b286`; explore=`98026774`; inspirations=`413b2e9d`, `9ff08546`

## Why this mutation
The current signal is a saturated intraday/overnight momentum clone with high turnover. I am replacing the return-ratio mechanism with a microstructure-based Corwin-Schultz spread proxy and incorporating a macro-conditioned tilt (USDRUB) to differentiate the signal from standard style anchors and reduce style correlation.

## Insights used
- style_diversification
- mechanism_reorientation
- information_decay

## Concrete changes from the parent
1. **Replaced price-return ratio with a Corwin-Schultz liquidity friction proxy (log high/low range).** — Standard momentum signals are saturated. Microstructure spreads capture liquidity-driven frictions which act as an independent anomaly, helping to lower style correlation.
2. **Integrated a macro-conditioned USDRUB tilt using a 40-day rolling correlation.** — Adding exogenous macro context differentiates the factor from canonical style anchors, as domestic stocks react differently to FX shocks based on their export/import profiles.
3. **Shortened the DECAYLINEAR smoothing window to 10 bars.** — Existing information decay (40 bars) was too slow for microstructure alpha. A shorter window allows the factor to react faster to immediate liquidity friction shifts.

