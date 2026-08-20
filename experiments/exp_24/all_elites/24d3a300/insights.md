# Factor `24d3a300` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`658445df`; explore=`4c9321b0`; inspirations=`36fa4cd4`, `b06aa2c3`

## Why this mutation
The previous mechanism achieved strong PnL but suffered from high turnover and poor Martin ratios; this version introduces a smoother, regime-aware liquidity normalization and a drawdown-based abstention mechanism to improve tail-risk management and lower turnover.

## Insights used
- High signal turnover (50.1) significantly penalizes fitness. Increase DECAYLINEAR windows or incorporate low-frequency filters to raise rank autocorrelation above 0.9, reducing the regularizer cost.
- Incorporate a trailing Calmar or drawdown-based signal filter to abstain from naming stocks during their peak-to-trough decline phases.

## Concrete changes from the parent
1. **Introduced a structural drawdown filter via trailing max-drawdown normalization to abstain from stocks in peak-to-trough decline phases.** — By penalizing stocks that are currently in significant drawdown periods, we improve the Martin ratio and focus capital on recovery-mode or stable assets, directly addressing the negative Martin_recency metric.
2. **Increased the DECAYLINEAR smoothing windows from [126, 252] to [252, 504] and added a rank-based autocorrelation check.** — Expanding the smoothing window effectively lowers turnover by filtering daily high-frequency noise, which helps reduce the negative regularizer impact identified in the lineage.
3. **Replaced the static liquidity factor window with a 20-day volatility-adjusted spread estimate.** — Dynamic volatility adjustment makes the liquidity cost robust to periods of high market stress, preventing the signal from overweighting unstable liquidity regimes.

