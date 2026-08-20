# Factor `17e05722` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`43c3d133`; explore=`d32b8de0`; inspirations=`49bf367d`, `b1ac8588`

## Why this mutation
I am separating the residual momentum and microstructure signals into two distinct components to allow for better library weighting, while simultaneously increasing decay windows to address the turnover penalty. I am also replacing the static regime-adjustment with a brent-oil price trend tilt to capture macro-sensitivity, addressing the poor recency-weighted Martin ratio.

## Insights used
- [strategy_mutation][beneficial][high]: The signal_turnover_ann is 55.8, causing a 0.139 drag on fitness. Increase DECAYLINEAR windows from 120 to 250 to reduce churn and improve rank_icir.
- [strategy_mutation][beneficial][high]: The regime_adjustment via FX volatility shows poor recency performance (martin_recency: -2.877). Replace USDRUB volatility with brent-oil price trend as a macro-conditioned tilt.
- [strategy_mutation][beneficial][high]: The current alpha blends residual momentum and microstructure signals. Separate them into two independent factors to allow the library to weight them based on style_max_corr.

## Concrete changes from the parent
1. **Increased decay windows in DECAYLINEAR from 120 to 250 bars.** — This directly targets the high signal turnover and heavy regularizer penalty, smoothing the alpha signal to improve rank persistence and ICIR.
2. **Replaced USDRUB volatility regime-adjustment with brent-oil price trend.** — The previous macro-scaling was ineffective for recency; brent-trend provides a more relevant macro-conditioning mechanism for MOEX stocks.
3. **Decomposed the alpha signal into two separate, non-blended components for momentum and microstructure.** — Separating the signals allows the library to independently optimize weights for different alpha mechanisms, potentially lowering style_max_corr and improving overall portfolio robustness.

