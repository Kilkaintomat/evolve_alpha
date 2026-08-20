# Factor `464c0c99` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3b6caa`; explore=`ee04f8aa`; inspirations=`88afc093`, `3439c8da`

## Why this mutation
This mutation preserves the microstructure reversal logic found in Parent 1 while addressing turnover and style-correlation issues identified in program insights. By incorporating a liquidity-adjusted residual momentum signal, the mechanism differentiates itself from standard vol-reversal style clones, targeting stock-specific skill rather than broad volatility bets.

## Insights used
- [strategy_mutation][harmful][high]: Current spread proxy has a style_max_corr of 0.962, indicating a near-duplicate of existing volatility factors. The mechanism lacks independence.
- [turnover_optimization][fragile][high]: The signal turnover is 406.4, resulting in a heavy regularizer penalty of 1.016. Need to increase signal persistence to reduce execution churn.
- [mechanism_design][beneficial][medium]: Corwin-Schultz proxy is a static volatility measure. Integrate liquidity-conditioned dynamics, such as volume-weighted spread or the interaction with daily turnover, to distinguish from standard vol-reversal.

## Concrete changes from the parent
1. **Integrated a liquidity-conditioned reversal signal by scaling the microstructure spread with the 60-bar median turnover ratio.** — Standard microstructure proxies are often style-correlated with simple volatility; by conditioning on liquidity (turnover), we isolate the information premium in stocks with diverging liquidity-volatility profiles.
2. **Replaced short-window EMA(20) with a DECAYLINEAR(60) window for signal persistence.** — Increasing the decay window directly addresses the excessive turnover penalty while improving signal smoothness and reducing rank autocorrelation.

