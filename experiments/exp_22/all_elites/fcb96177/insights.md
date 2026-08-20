# Factor `fcb96177` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d9f9c6ef`; explore=`f2cc12a9`; inspirations=`9b364f3d`, `9e9d7c1d`

## Why this mutation
This mutation preserves the robust beta-neutral momentum framework while replacing rigid, high-churn microstructure components with more stable, volume-based liquidity measures. By extending lookback windows and softening binary filters, we aim to reduce signal turnover and improve Martin recency, addressing the primary performance bottlenecks identified in the lineage.

## Insights used
- [turnover_reduction]
- [strategy_mutation]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Replaced hard binary momentum filter with a continuous signal-to-noise ratio.** — Binary switches cause abrupt rank changes and artificial drawdowns. Replacing them with a continuous weight improves signal stability and allows for smoother transitions between long and neutral states.
2. **Integrated an Amihud-based relative liquidity shock measure.** — Microstructure signals like VWAP deviation were too noisy. Using a rolling relative liquidity shock adds a distinct, lower-correlation mechanism that exploits liquidity risk premia.
3. **Extended EMA lookback windows for trend components from 126d to 252d.** — Shorter windows were overly sensitive to noise, causing high turnover (193.4) and poor rank autocorrelation (0.442). Longer windows increase stability and reduce turnover-related regularizer drag.

