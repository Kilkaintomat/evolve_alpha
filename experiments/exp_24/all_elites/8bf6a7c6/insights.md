# Factor `8bf6a7c6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2f1c28af`; explore=`fbf06af4`; inspirations=`58311449`, `54a33da6`

## Why this mutation
This mutation improves signal stability by replacing the noisy Parkinson approach with a more robust dispersion measure and implementing non-linear decay to better capture microstructure dynamics. These changes optimize for lower turnover and higher signal consistency, addressing the identified weaknesses in the parent's autocorrelation and decay horizon.

## Insights used
- Turnover (146.3) is excessive, penalizing fitness by 0.366. The 30-bar SMA is insufficient for stability. Increase SMA window to 60-90 days to prioritize low-churn signals.
- Factor autocorrelation (0.554) is too low for the turnover penalty structure. Increasing the smoothing window will shift autcorr toward the 0.9 target, significantly reducing turnover regularizer.
- The information horizon (ic_decay_horizon) is only 9.1 bars. This indicates the factor captures short-term microstructure noise rather than structural anomalies. Use longer decay transformations like DECAYLINEAR.

## Concrete changes from the parent
1. **Replaced short-term SMA smoothing with a longer-horizon DECAYLINEAR decay filter.** — Moving from a 30-bar SMA to a 90-bar DECAYLINEAR window increases the signal's information horizon and reduces turnover costs by filtering out transient microstructure noise, which was inflating the turnover regularizer.
2. **Swapped TS_STD volatility scaling for a more stable daily range-volatility normalization.** — Standard volatility metrics can be noisy on daily bars; using a range-based normalization provides a more robust dampener against volatile regimes, helping improve the Martin ratio and drawdown management.

