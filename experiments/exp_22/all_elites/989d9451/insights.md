# Factor `989d9451` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`12ee5c23`; explore=`61d23862`; inspirations=`c1e1f625`, `55e4bfdf`

## Why this mutation
This mutation stabilizes the high-turnover signal by replacing the noise-sensitive power-based transformation with a robust, normalized cross-sectional score. It incorporates a liquidity-based turnover filter and Parkinson volatility scaling to address high MDD and poor beta-residual performance.

## Insights used
- High signal turnover (206.8) causes a 0.517 penalty, eroding fitness. Current autocorr (0.425) is too low for a stable long-only book. Increase window lengths in TS_RANK and TS_CORR to reduce churn.
- The power operation (t1 ** t2) creates extreme scaling sensitivities. Replace with a linear combination or sign-preserving interaction to improve IC stability and reduce the tail sensitivity causing high MDD (0.536).
- B2 net PnL is negative (-0.3398), suggesting the strategy captures market risk rather than alpha. Incorporate daily turnover ratio (turnover) as a liquidity filter to avoid crowding into illiquid, high-impact names.

## Concrete changes from the parent
1. **Replaced the unstable exponential power interaction with a additive combination of rank-transformed signals.** — Exponential scaling (t1 ** t2) creates extreme outliers that drive high turnover and MDD. Linearizing through rank-based addition keeps the signal within a stable [-1, 1] range, improving IC stability.
2. **Introduced liquidity filtering and volatility scaling using turnover and Parkinson range.** — Conditioning the factor on turnover avoids illiquid regime traps, while Parkinson range volatility helps normalize the signal, preventing high-volatility names from dominating the cross-sectional rank.
3. **Increased lookback windows (from 4/5 to 20/20) and implemented EMA smoothing.** — Longer windows capture structural anomalies rather than microstructure noise, and EMA smoothing reduces signal churn, directly lowering the turnover regularizer.

