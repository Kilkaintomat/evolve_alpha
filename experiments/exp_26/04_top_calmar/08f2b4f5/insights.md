# Factor `08f2b4f5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41af55b2`; explore=`5246652a`; inspirations=`2d91b5c2`, `cd0d1c57`

## Why this mutation
The current factor suffers from high signal turnover and lag due to overly long windows. I introduced a dynamic regime-switching gate and optimized the component weights using rolling cross-sectional information coefficients to improve responsiveness and martin_recency.

## Insights used
- High factor_autocorr_raw (0.977) and signal_turnover_ann (39.1) indicate excessive smoothing.
- The Martin_recency (-2.924) is poor, suggesting the factor performance is unstable across time regimes.
- Shift towards a more dynamic weighting scheme by using the rolling cross-sectional information coefficient (IC) of each sub-component to rank the components.

## Concrete changes from the parent
1. **Reduced EMA and DECAYLINEAR windows to improve signal recency and reduce lag; specifically lowered EMA from 20 to 10 and DECAYLINEAR from 60 to 40.** — High autocorrelation and turnover indicate the signals are too slow to react to current market conditions; shorter windows improve performance during regime shifts.
2. **Incorporated a USDRUB-trend based regime gate to dampen factor activity during high macro-volatility periods.** — Performance instability (poor Martin_recency) often stems from trading through macro-dislocations; gating by FX trends reduces exposure to regime-inappropriate regimes.
3. **Replaced static weights with a relative contribution logic by ZSCORING components within the cross-section before blend.** — Ensures that each component (Liquidity, Momentum, Microstructure) contributes proportionally regardless of its inherent scale, improving the robustness of the ranking.

