# Factor `a2a8d52d` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`1b48fe52`; explore=`9f95a130`; inspirations=`382a06fa`, `085dacba`

## Why this mutation
I am replacing the overly stagnant 120-day EMA smoothing with a dynamic, microstructure-informed signal construction. By integrating Parkinson volatility to dampen noisy regimes and using a Corwin-Schultz-like spread proxy, the signal gains structural depth while reducing its reliance on crowded momentum/liquidity anchors.

## Insights used
- Factor similarity (style_max_corr=0.969) indicates high redundancy with momentum/liquidity anchors.
- Factor_autocorr_raw=0.999 implies excessive smoothing (EMA(..., 120)).
- Introduce non-linear interactions like volatility-adjusted volume flows (e.g., Parkinson volatility).

## Concrete changes from the parent
1. **Replaced excessive 120-day EMA smoothing with a 30-day decay-based approach for faster microstructure responsiveness.** — High autocorrelation (0.999) indicated a signal too sluggish to capture market regimes. Reducing the lookback window improves signal sensitivity to recent price action.
2. **Integrated Parkinson volatility normalization and Corwin-Schultz style spread proxy.** — Non-linear interaction between volatility and price range captures liquidity risk premia (Parkinson) and microstructure spreads, reducing dependence on crowded momentum anchors (improving style_max_corr).

