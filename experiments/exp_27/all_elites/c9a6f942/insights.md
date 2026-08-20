# Factor `c9a6f942` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`acd4a731`; explore=`d52e56be`; inspirations=`31a21ff8`, `e161f364`

## Why this mutation
The signal turnover was high and RankIC was weak, largely due to noisy Amihud interaction. I replaced the raw Amihud division with a smoother, liquidity-conditioned rank mechanism and incorporated an intraday range filter to better detect regime shifts in overnight gaps.

## Insights used
- [strategy_mutation][harmful][high]: The signal has low RankIC (0.001) and high turnover (36.1), causing the turnover regularizer to erode fitness. Current signal horizon is too short-term despite 60-day smoothing.
- [mechanism_discovery][fragile][high]: Amihud liquidity as a denominator creates extreme outliers and instability. Replace the raw division by Amihud with a ZSCORE or RANK-based interaction to bound the impact of liquidity spikes.
- [strategy_mutation][beneficial][medium]: The overnight gap signal uses simple scaling. Introduce an interaction with intraday range (High-Low) to detect overnight vs intraday regime shifts, as mandated by the instructions.

## Concrete changes from the parent
1. **Replaced direct Amihud division with a liquidity-conditioned ranking mechanism to bound impact spikes.** — Direct division by Amihud creates extreme outliers when liquidity dries up. By using RANK-based interactions, we regularize the signal intensity and prevent individual names from dominating the cross-section.
2. **Incorporated intraday range (High-Low) as a volatility-regime conditional filter.** — Intraday range provides context for the overnight gap, allowing the factor to distinguish between high-volatility regime shifts and idiosyncratic gaps, improving the signal-to-noise ratio.

