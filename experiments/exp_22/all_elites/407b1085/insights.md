# Factor `407b1085` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5883c1be`; explore=`61ee87e7`; inspirations=`c2f7eaca`, `55e4bfdf`

## Why this mutation
I am improving the signal responsiveness by replacing the static 15-day EMA with a faster 7-day decay to reduce autocorrelation, and incorporating a lottery-effect penalty (max daily return) to manage tail risk. These changes address observed weaknesses in signal turnover and tail-risk management while retaining the robust multi-factor construction.

## Insights used
- [strategy_mutation] (harmful) (high): Factor is too stable (autocorr 0.991) and suffers from high signal turnover (24.2). Replace the final EMA(15) smoothing with a faster decay to increase turnover and responsiveness to regime shifts.
- [strategy_mutation] (beneficial) (high): Current Martin ratio (-3.887) indicates poor tail-risk management. Incorporate a max-return penalty (lottery effect) by subtracting a small rank of recent max daily returns to avoid buying volatile junk.

## Concrete changes from the parent
1. **Replaced EMA(15) smoothing with a DECAYLINEAR(7) kernel.** — This increases signal turnover and responsiveness to immediate market regime shifts, addressing the high autocorrelation (0.991) identified as a bottleneck for fitness.
2. **Incorporated a negative lottery-effect penalty using the rank of 5-day rolling maximum daily returns.** — High-volatility lottery stocks often exhibit negative forward returns; penalizing these improves the tail-risk management reflected by the low Martin ratio.

