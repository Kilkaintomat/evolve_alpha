# Factor `b8eb7054` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ef9dbd23`; explore=`33acd7aa`; inspirations=`b93973d2`, `30e09f4d`

## Why this mutation
Increased the DECAYLINEAR smoothing window to 120 days to reduce high signal turnover and its associated regularizer cost, while incorporating a Parkinson volatility-range adjustment to improve tail-risk handling and path quality. These changes directly address the identified high turnover penalty and poor Martin recency metrics while maintaining the effective microstructure-based alpha mechanism.

## Insights used
- High signal turnover (107.7) is heavily penalized (turnover_reg: 0.269). Increase DECAYLINEAR window from 60 to 120-180 bars to stabilize the signal and reduce churn.
- The Parkinson volatility normalization (vol_scale) currently uses a 20-day window, appearing too localized. Experiment with longer windows (60-252) to create a more stable volatility regime adjustment.
- Incorporate a drawdown-based penalty (e.g., divide by TS_MAX(close, 252) / close) to favor trends over Mean Reversion in adverse regimes.

## Concrete changes from the parent
1. **Increased signal smoothing horizon using DECAYLINEAR; specifically increased the window from 60 to 120 bars.** — Signal turnover was excessively high (107.7); increasing the decay window slows down the factor ranking, reducing the turnover regularizer penalty and allowing the signal to capture more persistent trends.
2. **Extended the look-back window for Parkinson volatility normalization from 20 to 60 bars.** — The previous 20-day window was too sensitive to short-term noise; a 60-day window provides a more stable volatility regime estimate, improving path quality and reducing erratic rank changes.
3. **Integrated a trend-persistence filter by scaling the signal by the ratio of current price to its 252-day rolling high.** — This penalizes stocks in sharp drawdowns and rewards those near their highs, addressing the negative Martin recency by favoring persistent trends over impulsive mean-reversion signals.

