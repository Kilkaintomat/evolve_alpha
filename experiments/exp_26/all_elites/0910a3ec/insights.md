# Factor `0910a3ec` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a77cbf90`; explore=`6c171880`; inspirations=`1cd8c57a`, `96373d54`

## Why this mutation
I am introducing a regime-aware volatility filter to address the identified inconsistency in performance (martin_recency) and enhancing the microstructure signal by incorporating a liquidity-adjusted VWAP-Close divergence. This approach balances the proven robustness of rank-based normalization with targeted refinements to signal persistence and volatility-regime sensitivity.

## Insights used
- turnover_reduction
- risk_adjustment
- volatility_scaling

## Concrete changes from the parent
1. **Implemented a regime-switching volatility filter using a 5-day rolling Parkinson range to adaptively dampen signals during microstructure shocks.** — High-frequency volatility shocks often distort microstructure signals; adapting the Parkinson range window to be more responsive (5 days) allows the factor to down-weight noise during volatile periods, improving strategy robustness.
2. **Refined the VWAP-Close pressure component by normalizing it with a 5-day rolling liquidity-pressure multiplier.** — Standard VWAP pressure can be noisy; liquidity-weighting the signal helps isolate true mean-reverting alpha from temporary liquidity-induced price distortions, addressing the high style_max_corr.
3. **Increased the DECAYLINEAR smoothing window to 40 bars for the final factor output.** — Empirical evidence from the lineage shows that higher smoothing windows significantly reduce signal_turnover_ann and improve the fitness-penalized performance by enforcing persistence over high-frequency noise.

