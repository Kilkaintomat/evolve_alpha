# Factor `4f943def` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7e8ae30a`; explore=`7103582c`; inspirations=`7f0cba76`, `b9591cc2`

## Why this mutation
The current momentum-reliant factor suffers from style crowding and poor consistency. By shifting to a microstructure-based VWAP-relative signal and incorporating a volatility-adjusted path-quality metric, we aim to diversify the style signature and improve the recency-weighted Martin ratio.

## Insights used
- strategy_mutation
- mechanism_design
- policy_bias

## Concrete changes from the parent
1. **Implemented VWAP-relative price pressure as a proxy for microstructure-driven price momentum.** — Moving from raw price momentum to VWAP-relative divergence captures liquidity-driven price inefficiencies that are less correlated with standard momentum styles, helping to lower style_max_corr.
2. **Integrated Parkinson range volatility as a scaling factor for signal volatility.** — Parkinson volatility (high/low dispersion) is a more robust estimator of latent volatility than return-based standard deviations, providing a clearer normalization that should stabilize the Martin ratio and enhance consistency through regimes.
3. **Applied multi-scale DECAYLINEAR smoothing to balance signal responsiveness.** — Combining signals across different time horizons improves capture of disparate regimes, reducing the reliance on a single rigid window and improving information decay characteristics.

