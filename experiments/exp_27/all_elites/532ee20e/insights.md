# Factor `532ee20e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6bc9d324`; explore=`9ddfd741`; inspirations=`e7482ed0`, `ee19acfc`

## Why this mutation
I am introducing a cross-sectional signal based on the cross-sectional correlation between returns and USDRUB/Brent changes to capture macro-conditioned tilts, while simultaneously hardening the existing microstructure signal by replacing the raw spread proxy with a more stable, liquidity-weighted measure. This balances the exploration of new macro-linkages with the refinement of existing signal components to address the high-turnover observed in parent metrics.

## Insights used
- mechanism_expansion
- alpha_distribution
- turnover_regularization

## Concrete changes from the parent
1. **Implemented macro-conditioned tilts using USDRUB and Brent exchange rate sensitivities as a primary cross-sectional factor.** — Adding exogenous macro-contextual data helps align signal ranking with broader market regimes, which is vital for the beta-neutral book's alpha, as identified in the mechanism innovation insights.
2. **Normalized the Corwin-Schultz microstructure spread proxy using a liquidity-weighted rank (turnover / shares).** — Replacing the raw spread proxy with a liquidity-weighted measure reduces microstructure noise and prevents the signal from destabilizing during low-liquidity periods, reducing excess churn.
3. **Extended EMA smoothing window from 60 to 120 bars.** — This increases signal persistence and directly targets the high turnover (33.8) and high autocorr (0.973) observed in the lineage results, reducing transaction costs for the long-short book.

