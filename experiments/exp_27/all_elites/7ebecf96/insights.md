# Factor `7ebecf96` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`372753ca`; explore=`5ee490db`; inspirations=`e7482ed0`, `374997cf`

## Why this mutation
The previous gap-drift strategy was overly noisy and penalized by high turnover. By incorporating volume-price divergence (VWAP) as a microstructure pressure gauge and applying non-linear sign-based intensity scaling, we move away from noise-amplifying multiplication while capturing institutional flow pressure.

## Insights used
- strategy_mutation
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Introduced microstructure-informed volume-price divergence (CLOSE/VWAP - 1) to replace raw return multiplications.** — Standard price returns are noisy; by incorporating VWAP, we measure whether the price is trading at a premium or discount relative to the volume-weighted average, providing a cleaner signal of liquidity pressure.
2. **Replaced raw return multiplication with SIGN(gap) * ABS(drift) to emphasize directional intensity and reduce noise sensitivity.** — Multiplication often amplifies volatility-driven noise. Non-linear intensity scaling focuses the signal on the direction of the overnight gap while weighting it by the magnitude of intraday drift to identify genuine reversals.
3. **Increased signal smoothing horizon from 15 to 45 bars and incorporated volatility normalization (TS_STD).** — Increasing the EMA window directly lowers churn and turnover-related penalties, while volatility-normalizing the signal ensures that the alpha reflects structural behavior rather than regime-dependent volatility clusters.

