# Factor `d6a9c5f3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2b49ef61`; explore=`bb9e9dde`; inspirations=`19db83bc`, `98881900`

## Why this mutation
This factor improves upon the rigid parent by introducing a dynamic microstructure friction term (Amihud-style liquidity) and replacing static smoothing with a more responsive decay-based approach. The inclusion of Parkinson Range Volatility as a path-quality filter helps dampen noise, addressing the poor recent risk-adjusted performance observed in lineage.

## Insights used
- [strategy_mutation][beneficial][high]: Shift from pure price-based reversal to volume-conditioned flow dynamics to reduce turnover.
- [parameter_tuning][rigid][medium]: Replace with a dynamic scale like TS_STD.
- [strategy_mutation][fragile][medium]: Introduce a decay term on the mean reversion window (12) to favor more persistent, long-term trends over noisy short-term fluctuations.

## Concrete changes from the parent
1. **Introduced a liquidity-normalized volume-price flow component (Amihud approximation) to reduce turnover and add microstructure sensitivity.** — High autocorrelation and turnover were identified as key failure modes in the lineage. By conditioning signal flow on liquidity, the factor prioritizes names where price action is more 'information-rich' and reduces execution cost, aligning with the beneficial insight on volume-conditioned flow dynamics.
2. **Replaced static scaling with a dynamic Parkinson-volatility-normalized decay mechanism.** — Static scaling was brittle; normalizing by the 20-day Parkinson range volatility adapts to regime-specific price friction. Incorporating a decay-based smoothing (DECAYLINEAR) instead of a simple EMA allows for more nuanced capture of information decay as suggested by the lineage.

