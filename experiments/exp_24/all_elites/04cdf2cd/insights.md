# Factor `04cdf2cd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f4fdf29`; explore=`ca907563`; inspirations=`6ec6ba8e`, `62f7ecfb`

## Why this mutation
I integrated a liquidity-aware abnormal turnover mechanism to replace simple volume MA, which improves differentiation from overcrowded momentum clones. The signal is further robustified using a non-linear volatility adjustment and expanded smoothing windows to address the signal turnover/decay trade-off identified in the lineage.

## Insights used
- Signal turnover is 35.4x, significantly above the 10x target for low-churn. The DECAYLINEAR smoothing (120/240) is insufficient; increase smoothing windows or use more persistent operators to reduce turnover.
- Add Amihud or Corwin-Schultz liquidity measures. Current reliance on raw volume_ma (60d) is a common style; adding price-impact proxies will differentiate the mechanism and improve the style_max_corr profile.

## Concrete changes from the parent
1. **Replaced simple volume-based momentum with a liquidity-adjusted abnormal turnover signal.** — Abnormal turnover (current/moving average) captures liquidity-driven return dispersion, a more robust proxy for institutional flow than raw volume, helping reduce style correlation with standard momentum clones.
2. **Increased DECAYLINEAR smoothing windows and applied a non-linear volatility penalty.** — Expanding windows reduces high-frequency noise and stabilizes turnover; adding a power-based volatility control (SIGNEDPOWER) suppresses high-volatility, low-quality stocks more effectively than linear scaling.

