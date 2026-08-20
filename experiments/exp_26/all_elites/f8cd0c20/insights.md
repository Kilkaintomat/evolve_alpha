# Factor `f8cd0c20` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`44c94f0c`; explore=`b64be66d`; inspirations=`eb40344a`, `a202babd`

## Why this mutation
I am merging the robust drift-based momentum from the second parent with a refined, faster microstructure-based liquidity mechanism to improve the decay horizon and signal turnover. By replacing the overly slow 252-day EMA with a responsive 40-day EMA and introducing a rank-based liquidity-conviction filter, the factor will balance structural persistence with better reactivity.

## Insights used
- [strategy_mutation][beneficial][high]: The signal uses a 252-day EMA for smoothing, which is too slow (Autocorr 0.731). Reduce EMA window to 20-60 days to better capture recent alpha and improve RankICIR.
- [turnover_optimization][fragile][medium]: Annual turnover (118.1) is high, resulting in a 0.295 penalty. The current EMA(252) smoothing is inefficient. Introduce a stronger rank-based decay or reduce turnover by capping signal volatility.
- [strategy_mutation][beneficial][high]: Incorporate intraday microstructure metrics like Corwin-Schultz spread or Amihud liquidity instead of simple log-returns to replace the saturated momentum logic and improve style_max_corr (0.511).

## Concrete changes from the parent
1. **Replaced the slow 252-day EMA with a 40-day EWMA and introduced rank-based liquidity filtering.** — High turnover and low signal responsiveness were linked to the excessively long EMA window. A 40-day span balances the need for alpha decay with turnover reduction.
2. **Integrated an Amihud liquidity ratio as a cross-sectional filter for the momentum signal.** — Momentum signals often suffer from liquidity noise; weighting by Amihud ensures the signal captures institutional trend persistence rather than retail-driven volatility.

