# Factor `6e0fb3ed` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`4d0e7a1f`; explore=`2e7d0e0a`; inspirations=`5cfcdc7e`, `12430289`

## Why this mutation
I synthesized the structural trend-linearity of the R-squared factor with a volume-based liquidity filter and volatility normalization to address the 'stale signal' and 'high turnover' issues of the original mechanism. By introducing an abnormal volume scaler and Parkinson range volatility dampening, the signal gains robustness in liquidity-driven market phases while dampening lottery-like outliers.

## Insights used
- The current R-squared mechanism has high turnover (50 ann) and a slow autocorrelation (0.96). Introduce volume-based conditioning (e.g., turnover-weighting) to stabilize the ranking and reduce realized turnover costs.
- Factor autocorrelation (0.964) is excessive, leading to high signal stability but potentially trapping the book in stale, underperforming names. Incorporate a short-term reversal decay component to refresh signals.
- The low Martin ratio (-4.57) indicates poor risk-adjusted returns in recent blocks. Introduce a volatility-normalization layer (e.g., divide by trailing 20-day standard deviation) to penalize high-volatility price trends.

## Concrete changes from the parent
1. **Integrated an abnormal volume signal (volume divided by 20-day EMA of volume) to scale the core momentum mechanism.** — This ensures the factor only prioritizes trends supported by high liquidity, reducing the likelihood of being trapped in low-volume, noisy price moves.
2. **Added a Parkinson range volatility denominator (High/Low) to the factor expression.** — This replaces raw volatility metrics with a more sensitive intraday range-based dampener, which helps penalize high-drawdown names and improves the Martin ratio.
3. **Incorporated a short-term decay mechanism (EMA 10) on the final signal.** — This forces the signal to refresh more frequently, effectively lowering the autocorrelation and allowing the factor to adapt to rapid market changes.

