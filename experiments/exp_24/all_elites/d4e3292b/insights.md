# Factor `d4e3292b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c31edb1`; explore=`b06aa2c3`; inspirations=`b4764552`, `5b2c6783`

## Why this mutation
The prior factor suffered from extreme signal smoothing (EMA 60), which destroyed the information horizon. I am replacing this with a multi-factor composite of liquidity-conditioned VWAP divergence and overnight gap behavior to inject fresh alpha while maintaining structural stability.

## Insights used
- mechanism_oversmoothing
- feature_engineering
- new_mechanism

## Concrete changes from the parent
1. **Replaced excessive EMA-based signal smoothing with a multi-factor composite of VWAP divergence and overnight gaps.** — The previous EMA(60) lead to autocorrelation of 0.998 and an information horizon of 1.0; by using raw divergences and gaps, we allow the ranking to reflect current market dynamics while relying on cross-sectional normalization (ZSCORE) to control relative signal strength.
2. **Introduced liquidity-based conditioning using the Turnover Ratio.** — Directly conditioning the alpha on the turnover ratio helps isolate regimes where microstructure anomalies are most persistent, addressing the noise amplification issues found in previous price-only volatility normalizations.

