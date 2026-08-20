# Factor `d7374ad0` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`54a33da6`; explore=`fbf06af4`; inspirations=`58311449`, `b877c6b3`

## Why this mutation
I am combining the responsive beta-neutralization mechanics of the high-fitness lineage with a more robust structural liquidity estimate to address the high turnover regularizer observed in the recent generation. By refining the signal-to-noise ratio and introducing a decay-based smoothing mechanism, I expect to improve RankICIR while maintaining a low-churn profile.

## Insights used
- The current signal relies on Amihud (res_ret / impact) which is highly sensitive to noise. Replace Amihud with a Corwin-Schultz spread estimate (high/low ratio) to better capture microstructure-based liquidity premium.
- The beta-neutralization uses a 30-day window. Given the market regime changes, adapt this to a shorter 20-day window or use a decay-weighted regression (e.g., DECAYLINEAR) to improve residual return capture.
- High factor_autocorr_raw (0.905) and signal_turnover_ann (47.5) indicate the signal is too slow, causing excessive turnover costs. Introduce a faster-decay component to reduce lag.

## Concrete changes from the parent
1. **Replaced Amihud-based liquidity with a Corwin-Schultz spread estimate.** — Amihud sensitivity to outliers often creates noisy liquidity signals; using the log-ratio of high/low prices provides a more stable proxy for spread-based costs that enhances liquidity-adjusted performance capture.
2. **Transitioned to a DECAYLINEAR(20) window for beta-neutralization.** — Fixed-window regression captures older regimes that may no longer be relevant; decay-weighting allows the model to prioritize recent market-price correlations, improving the accuracy of beta-neutral residual returns.
3. **Optimized smoothing by blending EMA(63) and EMA(21).** — Static long-window smoothing causes high latent lag. By blending a medium-term trend anchor with a faster signal component, we maintain low turnover (high autocorrelation) while improving responsiveness to microstructure alpha.

