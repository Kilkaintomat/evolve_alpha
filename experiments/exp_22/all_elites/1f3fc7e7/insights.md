# Factor `1f3fc7e7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61ee87e7`; explore=`c2f7eaca`; inspirations=`543b961d`, `5883c1be`

## Why this mutation
The current signal suffers from high stagnation (autocorr 0.991) and poor tail management. By shifting from linear EMA smoothing to a faster decay and incorporating a max-return penalty to filter lottery-style junk, I aim to improve responsiveness and the Martin recency ratio simultaneously.

## Insights used
- [strategy_mutation][harmful][high]: Factor is too stable (autocorr 0.991) and suffers from high signal turnover (24.2). Replace the final EMA(15) smoothing with a faster decay to increase turnover and responsiveness to regime shifts.
- [strategy_mutation][beneficial][high]: Current Martin ratio (-3.887) indicates poor tail-risk management. Incorporate a max-return penalty (lottery effect) by subtracting a small rank of recent max daily returns to avoid buying volatile junk.

## Concrete changes from the parent
1. **Increased signal responsiveness by replacing EMA smoothing with a shorter-window DECAYLINEAR filter.** — High raw autocorrelation (0.991) indicates the signal is too sluggish to capture regime shifts; shortening the smoothing window allows the model to react faster to market information.
2. **Incorporated a lottery-effect penalty by subtracting the rank of recent maximum daily returns.** — High-volatility lottery stocks often underperform; penalizing names with extreme recent daily gains improves tail-risk management and aligns with the observed need to improve the Martin recency ratio.

