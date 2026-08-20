# Factor `7d9dca83` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f34ac6b2`; explore=`b5042fbc`; inspirations=`72be62d8`, `a795b88c`

## Why this mutation
The prior factor suffered from high turnover and noise due to raw volatility/liquidity interactions. By incorporating DECAYLINEAR to smooth the liquidity proxy and normalization via ZSCORE on components before cross-sectional ranking, we target structural alpha while suppressing high-frequency churn.

## Insights used
- The signal_turnover_ann of 82.0 is excessively high, leading to a large turnover_reg penalty (0.205). Mutation should increase EMA window or use DECAYLINEAR to stabilize the ranking.
- The liquidity proxy uses EMA(60), which is slow. The RankIC is near-zero (0.0059). Switch to shorter windows (e.g., 20) or use a non-linear scaling (e.g., SIGNEDPOWER) to boost sensitivity.
- The Parkinson volatility component is relatively stable, but the Amihud/Volume interaction (raw_signal) is dominated by outliers. Apply ZSCORE on the components before division to stabilize the cross-sectional ranking.

## Concrete changes from the parent
1. **Replaced simple EMA smoothing on Amihud and volatility with DECAYLINEAR to prioritize recent structural shifts while reducing high-frequency noise.** — DECAYLINEAR provides a more responsive yet smoother decay profile than EMA, allowing the model to capture active liquidity shocks more effectively without the high-frequency volatility that was causing excessive turnover.
2. **Standardized component parts (Parkinson volatility and Amihud proxy) using ZSCORE before combining into the final liquidity risk signal.** — Outliers in the Amihud calculation were dominating the signal interaction. Z-scoring these inputs ensures the signal is based on relative cross-sectional positioning rather than volatile raw levels, which stabilizes the ranking for the 10-stock long-only book.

