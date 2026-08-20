# Factor `6d3028d5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1103373a`; explore=`233d70e0`; inspirations=`29172755`, `2ca5cc2c`

## Why this mutation
I am introducing a multi-component signal that blends liquidity-based friction with macro-conditioned momentum to break current style correlations, while simultaneously increasing the decay window to satisfy the turnover-regularization requirement. This approach balances the need for regime-aware alpha with the structural imperative for low signal churn.

## Insights used
- The current signal (vol_anomaly / illiquidity) correlates highly with liquidity style (style_max_corr=0.587). Mutation should incorporate macro-conditioning or cross-sectional lead-lag to diversify the mechanism.
- Signal turnover is 21.5, significantly above the 10x target for slow factors. The 60-day DECAYLINEAR is likely too aggressive for volatility-sensitive signals; reduce or replace with longer-term EMA.
- The factor ignores exogenous context. Given the MOEX market structure, multiplying the signal by the recent trend of USDRUB or Brent changes could improve market-neutral performance.

## Concrete changes from the parent
1. **Integrated macro-regime interaction by multiplying the microstructure signal with the rolling 60-day trend of USDRUB; specifically used `np.sign(SLOPE_T(usdrub, 60))`.** — This breaks style correlation with pure liquidity factors and adds regime-awareness to the alpha mechanism, improving the signal's adaptability to macro shocks.
2. **Increased the smoothing decay window from 60 days to 120 days for the primary signal path.** — Extending the decay window directly addresses the excessive turnover (21.5) by forcing higher persistence in the signal ranking, reducing the regularizer cost and improving the Martin ratio.
3. **Added a secondary microstructure component comparing closing price to VWAP to capture intraday pressure.** — Incorporating VWAP-to-close deviation adds an orthogonal signal component to the illiquidity measure, enhancing cross-sectional information content and RankIC.

