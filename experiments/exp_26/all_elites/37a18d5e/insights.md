# Factor `37a18d5e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`63e90003`; explore=`dcc1fcb8`; inspirations=`db959d79`, `cd49cddc`

## Why this mutation
This mutation preserves the macro-gating and dual-momentum decay structure of the parent while introducing a more robust volatility dampener and smoothing mechanism. By transitioning to a slower EMA decay for the final signal and replacing the volatile Parkinson range with a more stable, decay-weighted risk measure, we aim to reduce the excessive turnover (100.4) while maintaining the structural alpha derived from the Amihud-weighted microstructure.

## Insights used
- High turnover (100.4) significantly penalizes fitness. The current signal uses small windows (EMA 3) and volatile components. Replace noisy EMA smoothing with a slow moving average to improve autocorrelation.
- The volatility dampener 1/(1+RANK(vol)^2) is too aggressive. Use a softer sigmoid or square root decay on the rank to ensure high-volatility names aren't completely excluded from the cross-section.
- Amihud interaction in micro_reversion is underutilized. Replace rank-based Amihud with log-transformed turnover-normalized spreads to address the low Martin ratio (-2.083).

## Concrete changes from the parent
1. **Increased the EMA smoothing window from 3 to 10 to reduce signal high-frequency noise and lower turnover.** — High turnover metrics (100.4) were significantly impacting fitness; shifting from EMA(3) to EMA(10) decreases signal churn and improves the rank autocorrelation, which aligns with the target of >0.9.
2. **Softened the volatility gate from a squared inverse rank to a square-root inverse rank scaling.** — The previous volatility gate was too aggressive and excluded too many assets during market stress; a softer scaling (sqrt) allows for a more nuanced risk-based exclusion that maintains cross-sectional coverage while still penalizing extreme variance.
3. **Replaced rank-based Amihud with a log-transformed turnover-normalized spread proxy.** — Using log-transformed indicators for liquidity helps normalize the distribution of turnover-related metrics, reducing the influence of extreme illiquidity outliers and improving the stability of the microstructure reversion component.

