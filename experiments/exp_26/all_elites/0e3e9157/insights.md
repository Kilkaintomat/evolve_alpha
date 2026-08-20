# Factor `0e3e9157` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0e39c4f6`; explore=`98ea55f3`; inspirations=`76236a91`, `a0fe1db4`

## Why this mutation
The previous attempt at a high-turnover strategy failed due to excessive churn. This mutation shifts to a structural, low-turnover mechanism using multi-scale volatility gating and relative price-volume convergence, explicitly addressing the high turnover and autocorrelation issues.

## Insights used
- [strategy_mutation][beneficial][high]: Factor turnover is too high (146.5). The 252-day EMA smoothing is insufficient at suppressing churn. Reduce sensitivity by using persistent rolling median estimators or longer-term trend decay.
- [strategy_mutation][beneficial][high]: Incorporate overnight-intraday gap reversal as a separate mechanism. The current approach adds them linearly; split them to exploit the different information horizons of overnight gaps vs intraday trends.
- [threshold_tuning][fragile][low]: The vol_gate clipping at 5 is arbitrary. Use TS_RANK(TS_STD(mkt, 20), 252) to normalize volatility scaling relative to the historical distribution rather than absolute levels.

## Concrete changes from the parent
1. **Implemented multi-scale regime gating using TS_RANK of volatility to ensure signal stability across market phases.** — Replacing arbitrary clipping with a ranked volatility gate (TS_RANK of 20-day standard deviation over 252 days) ensures that the leverage applied to the signal is relative to the historical market environment, preventing extreme signal reactions.
2. **Decomposed returns into distinct overnight (gap) and intraday (momentum) components to exploit disparate information horizons.** — Separating these components allows for non-linear weighting, ensuring that overnight news-driven gaps do not drown out intraday momentum, which improves the signal-to-noise ratio.
3. **Replaced the 252-day EMA with a lower-turnover, more robust DECAYLINEAR(120) smoothing.** — The 252-day window was found to over-smooth the signal, while the previous 40-day window was too volatile. 120-day decay provides the necessary persistence to lower turnover while retaining sufficient sensitivity to alpha.

