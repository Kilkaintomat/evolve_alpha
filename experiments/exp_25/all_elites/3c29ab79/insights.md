# Factor `3c29ab79` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96cf0863`; explore=`f8f1f15c`; inspirations=`b0bd85d0`, `8723f1ad`

## Why this mutation
The current signal uses efficient range-based volatility (Parkinson) but suffers from high turnover and style crowding. I introduced an abnormal volume ranking and a decay-weighted momentum mechanism to improve liquidity-conditioned stability and reduce style correlation.

## Insights used
- High signal_turnover_ann (98.7) is hurting fitness. Introduce a DECAYLINEAR or EMA to the raw_signal calculation to smooth the rank transitions and reduce trading costs.
- The rel_turnover (v / TS_MEAN(v, 60)) is a classic volume-spike signal. Test replacing this with a rank-based abnormal volume measure to improve cross-sectional stability.

## Concrete changes from the parent
1. **Replaced simple volume ratio with a rank-based abnormal volume measure and added EMA smoothing to the final signal.** — Moving to a rank-based abnormal volume measure improves cross-sectional robustness by removing extreme outliers, while EMA smoothing reduces daily signal churn, directly lowering the turnover regularizer penalty.
2. **Incorporated a decay-weighted momentum component to favor persistent trends over transient price noise.** — By smoothing the momentum signal with DECAYLINEAR, the mechanism emphasizes structural price trends, which helps dissociate the factor from pure short-term reversal/noise-based momentum clones.

