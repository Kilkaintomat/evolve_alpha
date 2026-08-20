# Factor `1a7a4e80` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`791e5f0d`; explore=`ddacea3c`; inspirations=`52bb5199`, `59a4b5ae`

## Why this mutation
The signal turnover is currently too high due to sensitive components. We address this by replacing the Corwin-Schultz proxy with a less noisy Amihud-based volume-to-return ratio, lengthening the decay windows to 120 days, and softening the regime filter to reduce daily churn while maintaining idiosyncratic signal strength.

## Insights used
- signal turnover (54.2) is excessively high for a long-only book, driving a large turnover penalty (0.135). The indicator is too responsive to daily noise.
- The Corwin-Schultz spread proxy in step 3 is noisy. Replace it with the Amihud volatility-to-volume ratio which is more robust to ruble-denominated liquidity shocks.
- The decay horizon is too short (2.7 bars), causing high churn. Increase the DECAYLINEAR window in step 7 from 60 to 120, and the EMA window from 20 to 60 to slow turnover.

## Concrete changes from the parent
1. **Replaced the noisy Corwin-Schultz spread proxy with an Amihud-based liquidity factor derived from absolute returns divided by volume.** — Corwin-Schultz often overreacts to high-low noise in Russian markets; a smoothed Amihud ratio provides a more stable liquidity proxy, improving signal robustness.
2. **Increased signal smoothing windows from 60/20 to 120/60 and replaced tanh-based regime filters with a smoother moving average.** — Longer smoothing windows reduce unnecessary daily rebalancing (churn), while a smoother regime filter prevents abrupt signal flips that negatively impact long-only book turnover costs.

