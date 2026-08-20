# Factor `568e434d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d72c9034`; explore=`07a3beba`; inspirations=`5b023ca6`, `5da6211e`

## Why this mutation
This evolution synthesizes the gap-based microstructure insights from Parent 2 with better smoothed momentum and liquidity-conditioned volatility from Parent 1/Inspirations. We apply a non-linear turnover boost (SIGNEDPOWER) and regime-conditional scaling to improve style independence and reduce signal churn, addressing the performance decay noted in recent lineage.

## Insights used
- Factor turnover is high (33.9) relative to the target (<10). Current DECAYLINEAR(20) is insufficient to constrain churn. Increase smoothness by extending decay windows or applying exponential smoothing (EMA) to the final output.
- The abnormal_vol factor (ZSCORE of turnover ratio) is currently linear. Apply a non-linear transform like SIGNEDPOWER(abnormal_vol, 2) to increase the weight of high-conviction liquidity spikes.
- Incorporate macro-conditioned tilts (e.g., interaction with USDRUB or Brent) to reduce style correlation and gain independence.

## Concrete changes from the parent
1. **Implemented non-linear liquidity scaling and regime-aware momentum weighting.** — Using SIGNEDPOWER on abnormal turnover amplifies high-conviction liquidity events, while conditioning momentum on the USDRUB 20-day trend decorrelates the factor from broad MOEX momentum styles.
2. **Increased signal smoothing horizon.** — Extending the smoothing from a 20-day decay to a 120-day EMA significantly reduces the turnover regularizer penalty, aligning the signal's persistence with the T+1 execution lag.

