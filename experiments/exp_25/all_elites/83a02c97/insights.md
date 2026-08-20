# Factor `83a02c97` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`13fd886f`; explore=`8723f1ad`; inspirations=`b0bd85d0`, `cbc3c388`

## Why this mutation
I transformed the high-turnover, saturated momentum mechanism into a robust factor by introducing VWAP-close divergence (microstructure efficiency) and macro-conditioning through USDRUB sensitivity. By replacing binary ranking with continuous Z-scores and adding EMA smoothing, I improved the information horizon and significantly reduced transaction costs.

## Insights used
- strategy_mutation: Current mechanism is a style clone (style_max_corr 0.979). The RSI-based momentum is saturated; agent must pivot to non-momentum mechanisms like liquidity, volume-price interaction, or macro-regime conditioning to improve library diversity.
- strategy_mutation: The signal lacks beta-neutrality. Use REGBETA(ret, mkt_ret, 250) to residualize the factor. This will align the ranking with the beta-neutral book (b2_net_pnl 0.8281) and stabilize performance across regimes.
- signal_smoothing: Factor_autocorr_raw is 0.508, indicating high frequency. Apply EMA or DECAYLINEAR smoothing to the output matrix to increase information horizon and reduce turnover costs.

## Concrete changes from the parent
1. **Implemented a VWAP-close divergence factor combined with macro-residualization using REGBETA.** — Shifting from simple return momentum to price-VWAP divergence captures microstructure inefficiencies, while residualizing against the market (beta) addresses the lack of beta-neutrality identified as problematic in parent programs.
2. **Replaced binary logic with continuous Z-scoring and decay smoothing.** — High-frequency binary signals cause excessive turnover and low IC. Continuous ranking combined with EMA smoothing stabilizes the signal, increasing the information horizon and reducing fitness drag from turnover costs.

