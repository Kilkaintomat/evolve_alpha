# Factor `981b9f10` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1535268c`; explore=`a0226e20`; inspirations=`c6de47e0`, `e5cef994`

## Why this mutation
This mutation targets the high signal turnover and poor Martin recency of the parent by introducing a volatility-scaled, liquidity-adjusted momentum mechanism with shorter, more adaptive smoothing windows. The construction replaces rigid equal-weighted components with a regime-aware synthesis that emphasizes microstructure conviction, expected to improve RankICIR and reduce churn.

## Insights used
- performance_bottleneck
- turnover_reduction
- mechanism_expansion

## Concrete changes from the parent
1. **Shortened EMA windows from 40 to 15 bars to align with the observed information decay horizon.** — The original 40-bar smoothing window was too long for the 4-bar information horizon, leading to delayed signals and excessive turnover. Shorter windows improve agility.
2. **Integrated an Amihud-based liquidity dampener into the signal construction.** — Liquidity-sensitive weighting helps differentiate between ephemeral price noise and genuine liquidity shocks, which should improve the signal-to-noise ratio in the beta-neutral book.
3. **Applied a non-linear volatility regime gate using a concave scaling function instead of linear TS_RANK.** — Linear TS_RANK scaling was too binary in high-vol regimes; a smoother, continuous scaling function allows for more graceful signal degradation.

