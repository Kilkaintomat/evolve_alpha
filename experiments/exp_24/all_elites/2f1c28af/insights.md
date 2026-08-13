# Factor `2f1c28af` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`64e7c772`; explore=`65233e62`; inspirations=`4a9668af`, `86cd254a`

## Why this mutation
The factor incorporates price-volume interaction with volatility normalization to dampen turnover and improve risk management. By replacing raw high-low ranges with relative price-channel position and incorporating a volatility-scaling term, the factor targets a more robust, lower-turnover mechanism.

## Insights used
- The current factor uses price-volume interaction (high-low range). With a signal_turnover_ann of 84.4, the strategy is too active. Increase the SMA_CN window or apply decay to slow down signal turnover.
- The martin_recency is -3.3, indicating poor drawdown management. Introduce a volatility-scaling component, such as dividing the signal by the trailing 20-day standard deviation of returns.
- Current factor relies on raw price relative returns. Shift to beta-residual returns by subtracting 250-bar rolling market beta, directly targeting the specific skill metric the harness evaluates.

## Concrete changes from the parent
1. **Integrated a 20-day trailing volatility scaling factor to normalize the signal.** — Volatility-adjusted signals respond better to market regimes, reducing drawdown depth and improving the martin_recency metric.
2. **Increased smoothing window in SMA_CN to 30 days to decrease signal turnover.** — Lengthening the smoothing window creates a more stable, lower-turnover ranking, reducing execution costs and improving overall net fitness.
3. **Beta-neutralized the return component by subtracting 250-bar rolling market beta.** — Targeting residual returns directly aligns the factor with the harness evaluation metric, ensuring the alpha represents stock-specific skill rather than market beta.

