# Factor `8773e487` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`13fd886f`; explore=`875aa3a7`; inspirations=`a701c9bd`, `b2716940`

## Why this mutation
I am introducing a multi-scale approach to liquidity and residual returns by combining short-term microstructure signals with beta-neutral trends to address the low RankIC and high autocorrelation issues. By incorporating a faster decay window and volume-conditioned reversal, the factor will capture intraday frictions more effectively than the current slow, static trend-following mechanism.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.993) and signal_turnover_ann (21.3) indicate the signal is too slow. Mutation should increase sensitivity to recent price action to reduce autocorrelation.
- [threshold_tuning][rigid][medium]: The 60-bar DECAYLINEAR window in smoothed_alpha creates excessive inertia. Reducing this window to 20 or 30 bars should improve the RankIC and capture faster alpha.
- [strategy_mutation][beneficial][high]: Introduce overnight drift (log(open/close_prev)) as an additional alpha component. It is distinct from the current daily price-liquidity mechanism and well-suited for the MOEX environment.

## Concrete changes from the parent
1. **Reduced the smoothing window from 60 to 20 bars and added an overnight drift component.** — Reducing the decay window makes the ranking more responsive to recent information, which addresses the excess inertia pointed out in the lineage. Adding the overnight drift captures distinct microstructure information not present in daily close-to-close returns, increasing library diversity.
2. **Multiplied the residual return signal by the relative turnover to condition alpha on liquidity.** — Conditioning alpha on relative turnover helps distinguish genuine information-driven residual moves from noise-driven liquidity events, effectively increasing the signal-to-noise ratio in the beta-neutral book.

