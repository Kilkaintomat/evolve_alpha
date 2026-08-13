# Factor `38057100` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`742c3cb6`; explore=`fff1818e`; inspirations=`79743b89`, `3c7456ef`

## Why this mutation
I combined the robust trend momentum from the high-performing parent with an intraday liquidity-volatility gate and introduced an overnight-gap component to capture neglected alpha sources. By applying non-linear scaling (signed power) to the signal, I aim to improve tail-sensitivity while maintaining stability via a longer decay window to address turnover concerns.

## Insights used
- turnover_optimization
- mechanism_expansion
- signal_scaling_bias

## Concrete changes from the parent
1. **Introduce a multi-component alpha signal by combining trend momentum, microstructure reversion, and overnight-gap behavior.** — Diversifying the signal sources (momentum + reversion + gap) reduces reliance on a single style anchor, improving the information ratio in diverse market regimes.
2. **Apply a non-linear scaling transform (SIGNEDPOWER) to the combined raw signal before final ranking.** — Non-linear scaling amplifies strong signal tails, which helps the beta-neutral book distinguish between high-conviction outperformers and underperformers, addressing the bias against the short leg.
3. **Extend smoothing windows (DECAYLINEAR(120), TS_MEAN(vol, 120)) and refine the volatility-liquidity gate to suppress churn.** — Longer windows effectively reduce high-frequency signal noise and transaction costs, directly targeting the high turnover drag observed in previous lineage.

