# Factor `ad2fb200` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7ad2a159`; explore=`227f4766`; inspirations=`9c8944fb`, `d751a6fb`

## Why this mutation
The current mechanism is style-crowded and suffers from high turnover. By incorporating liquidity-based microstructure signals (Amihud/Corwin-Schultz proxy) and exogenous macro-conditioning (USDRUB trend), we differentiate the factor from momentum clones and improve signal persistence.

## Insights used
- Replace close-price slope with liquidity-based signals.
- Introduce exogenous macro conditioning.
- Avoid pure price momentum.

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity metric (return / volume_ruble turnover) to identify stocks with structural microstructure friction.** — Liquidity-based anomalies are distinct from pure momentum, helping to lower style correlation (style_max_corr) and capture persistent microstructure-driven alpha.
2. **Added an exogenous macro-regime filter that scales the signal by the 20-day trend of USDRUB.** — Conditioning on macro regimes (USDRUB) provides a structural basis for signal persistence, moving away from purely price-based momentum that is prone to noise.

