# Factor `39e47930` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f216b10`; explore=`e858b593`; inspirations=`868c33a9`, `c3c2984d`

## Why this mutation
I addressed the excessive turnover by significantly lengthening the EMA smoothing windows (from 20/40 to 60/120) to stabilize the ranking and reduce regularizer drag. Simultaneously, I introduced a macro-regime switch using the 60-day USDRUB trend to modulate the core alpha signal, adding a layer of structural adaptability.

## Insights used
- The 126-bar EMA smoothing is excessive (autocorr 0.994), causing high signal lag. Reduce the EMA window to 20-60 to improve the IC decay horizon and sensitivity to recent market regime shifts.
- Turnover is excessive (signal_turnover_ann: 46.6), causing high regularizer costs (0.117). The raw factor is too responsive; increase EMA windows (e.g., to 60-120) to stabilize rank and lower turnover.
- Add a macro-conditioned component: multiply the factor by the sign of the 20-day trend of USDRUB. This introduces an exogenous regime-switching logic to improve beta-residual performance.

## Concrete changes from the parent
1. **Stabilized alpha signal by increasing EMA smoothing decay windows to 60 and 120 bars.** — High turnover metrics (46.6) in previous generations indicated excessive noise-chasing; lengthening the EMA windows forces the alpha to capture more persistent structural trends and reduces the turnover penalty.
2. **Integrated an exogenous macro-regime filter based on the 60-day trend of the USDRUB exchange rate.** — Conditioning the factor on the macro-environment helps adapt the alpha signal to shifting market regimes, improving beta-residual performance by filtering for macro-favorable periods.

