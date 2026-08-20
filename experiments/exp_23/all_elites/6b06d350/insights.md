# Factor `6b06d350` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c91978df`; explore=`3ffe28b3`; inspirations=`e6e8cf89`, `b8eb7054`

## Why this mutation
This mutation preserves the high-conviction microstructure components (VWAP divergence, Corwin-Schultz spread) while addressing the turnover and Martin ratio issues identified in the parent. I introduced a 'Liquidity Shock' component to improve responsiveness and replaced multiplicative scaling with additive weighting to reduce volatility-induced drawdown, stabilizing the signal against regime shifts.

## Insights used
- strategy_mutation [beneficial] [high]: Current signal turnover (256) is too high, leading to a massive 0.641 penalty. Increase the decay windows for vwap_signal or apply a smoother to raw_signal to improve rank autocorrelation.
- policy_bias_optimization [beneficial] [medium]: The factor uses turnover_adj (relative volume) to scale, but Rank(liq_spread) dominates too much. Re-parameterize the composite signal to use a weighted average rather than a multiplicative product to reduce volatility.
- strategy_mutation [beneficial] [medium]: The vwap_signal is a pure intraday reversal. Add a term based on the overnight gap (open/prev_close) to capture the lead-lag effect often present in the MOEX universe.

## Concrete changes from the parent
1. **Shifted from multiplicative factor interaction to weighted additive combination; replaced simple products with normalized additive components.** — Multiplicative interactions amplify signal volatility and risk concentration in extreme outliers. Converting to a weighted additive approach stabilizes the signal, directly addressing the poor Martin ratio and excessive turnover penalty.
2. **Introduced a 'Liquidity Shock' indicator and overnight gap component to expand alpha sources.** — Expanding the signal space beyond just spread and VWAP divergence diversifies the alpha. The gap component captures intraday reversal mechanics, while liquidity shock filters out names subject to sudden stress.
3. **Increased decay windows to 180-252 days for microstructure components and applied smoother normalization.** — Extending decay windows reduces high-frequency noise and lowers signal turnover, directly counteracting the 256.4 annual turnover penalty while improving rank autocorrelation.

