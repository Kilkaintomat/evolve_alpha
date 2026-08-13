# Factor `3e959552` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`791e5f0d`; explore=`ddacea3c`; inspirations=`52bb5199`, `de59b3b4`

## Why this mutation
The existing factor suffers from excessive signal turnover and high style correlation. By replacing the noisy Corwin-Schultz spread with a more robust Amihud-based liquidity filter and extending the decay windows, we aim to filter out microstructure noise and improve long-term signal persistence. This approach preserves the successful beta-neutral architecture while smoothing the alpha capture to address the high turnover penalty.

## Insights used
- The signal turnover (54.2) is excessively high for a long-only book, driving a large turnover penalty (0.135). The indicator is too responsive to daily noise.
- The decay horizon is too short (2.7 bars), causing high churn. Increase the DECAYLINEAR window in step 7 from 60 to 120, and the EMA window from 20 to 60 to slow turnover.
- The Corwin-Schultz spread proxy in step 3 is noisy. Replace it with the Amihud volatility-to-volume ratio which is more robust to ruble-denominated liquidity shocks.

## Concrete changes from the parent
1. **Replaced the volatile Corwin-Schultz spread proxy with an Amihud liquidity penalty using a 60-day rolling mean.** — Corwin-Schultz was identified as noisy and style-correlated; the Amihud ratio is a standard, more robust measure for ruble liquidity shocks, reducing spurious trading signals.
2. **Increased signal smoothing parameters from (60, 20) to (120, 60) for DECAYLINEAR and EMA respectively.** — Expanding the decay windows slows the signal's response to daily price noise, directly reducing annual signal turnover ('churn') and the associated fitness penalty.

