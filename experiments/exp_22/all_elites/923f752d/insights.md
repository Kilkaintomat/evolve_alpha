# Factor `923f752d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`6e337585`; explore=`d2c0c9c6`; inspirations=`513bb5ac`, `a9bb2c51`

## Why this mutation
The current model suffers from excessive signal lag due to a 45-day EMA. I am replacing the static EMA-based trend with a faster 20-day decay-weighted momentum oscillator and introducing a volatility-normalized Amihud shock to replace the redundant pressure component. These changes aim to improve the IC decay horizon and enhance the responsiveness of the alpha factor to short-term reversals and liquidity shocks.

## Insights used
- strategy_mutation[harmful][high]
- strategy_mutation[beneficial][high]
- threshold_tuning[rigid][medium]

## Concrete changes from the parent
1. **Replaced the 45-day EMA with a 20-day DECAYLINEAR momentum oscillator.** — The 45-day EMA induced excessive lag and high autonomy; reducing the window and switching to linear decay allows the model to capture short-term regime changes more effectively.
2. **Integrated an Amihud liquidity shock component using a 252-day rolling mean.** — Replacing static pressure measures with a liquidity shock component diversifies the signal source beyond price-based momentum, reducing dependence on crowded residual-momentum styles.
3. **Adjusted macro-conditioning to a more responsive EMA-based FX change.** — Switching from a binary pct_change to a smoothed EMA of daily log-changes provides a more fluid transition, reducing the abruptness of signals and improving consistency across regimes.

