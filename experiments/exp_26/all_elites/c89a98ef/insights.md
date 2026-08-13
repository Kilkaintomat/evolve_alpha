# Factor `c89a98ef` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`44c94f0c`; explore=`884e6dec`; inspirations=`c6de47e0`, `5c2d28f5`

## Why this mutation
I am addressing the harmful signal turnover and near-zero RankIC by flipping the signal sign, reducing the EMA window, and introducing a macro-regime filter. This combination should stabilize the alpha signal while allowing for faster response to liquidity-driven mean reversion.

## Insights used
- [strategy_mutation][harmful][high]: Factor displays very high signal turnover (63.8) compared to the raw autocorrelation (0.908), suggesting the rank transformation is too sensitive to short-term noise.
- [policy_bias][harmful][high]: The RankIC (-0.0020) is near zero, indicating the current combination of spread and gap is not capturing consistent directional alpha. Flip the sign of the raw_signal.
- [mechanism_innovation][beneficial][medium]: Introduce a macro-conditioning term by multiplying the signal by the sign of the recent (20d) trend of USDRUB; macro-regime filtering often enhances residual-book stability in the MOEX universe.

## Concrete changes from the parent
1. **Flipped the raw signal sign and introduced a macro-regime filter using USDRUB trend.** — Given the negative RankIC, inverting the signal addresses the directional bias. Multiplying by the 20-day trend sign of USDRUB filters for macro-regime stability, increasing confidence in the signal.
2. **Reduced EMA smoothing window to 8 days.** — To better handle the 1-bar IC decay and reduce latency, shortening the EMA window improves signal agility and captures fast-moving liquidity shocks more effectively.

