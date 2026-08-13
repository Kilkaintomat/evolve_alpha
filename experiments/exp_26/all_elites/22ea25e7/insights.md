# Factor `22ea25e7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e21a63bf`; explore=`1f2a17b6`; inspirations=`f2c5f967`, `af452b3f`

## Why this mutation
I introduced a regime-aware macro conditioning layer to improve Martin ratio consistency and blended a fast microstructure reversal signal to improve RankIC decay. The transition to ZSCORE for component normalization balances the influence of volume and price metrics, addressing the dominance of the momentum leg observed in the legacy factor.

## Insights used
- Current signal turnover is too high (48.2) compared to the target (<10), driving a 0.12 turnover tax. Increase smoothing windows in SCALE components to stabilize rank autocorrelation.
- The factor decay horizon (14.5 bars) is relatively slow. Consider blending the current signal with a faster (1-3 day) microstructure-based reversal component to improve RankIC (0.0059).
- Include a macro-conditioned tilt using USDRUB or Brent price trends, interacting with existing momentum, to provide regime-dependent alpha that is currently absent in the pure microstructure/momentum blend.

## Concrete changes from the parent
1. **Integrated an adaptive macro-conditioning factor based on the 20-day trend of USDRUB.** — Adding USDRUB macro-conditioning creates regime-dependency in the factor; it encourages the strategy to lean into momentum or reversal depending on the currency trend, stabilizing performance and improving recency-weighted consistency.
2. **Replaced SCALE-based component weighting with ZSCORE normalization and introduced short-term microstructure decay.** — ZSCORE prevents individual components from overwhelming the cross-section. Blending in a faster 3-day microstructure reversal component addresses the slow decay horizon of the original momentum-heavy signal.

