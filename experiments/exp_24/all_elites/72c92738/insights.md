# Factor `72c92738` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`545eb70b`; explore=`19b26c59`; inspirations=`1a3ad880`, `69e21568`

## Why this mutation
The model incorporates a fast 20-bar realized volatility component to penalize sudden price spikes, aiming to improve drawdown management (Martin ratio). Simultaneously, it increases signal smoothing windows beyond 240 bars to lower turnover and approach the 0.9 autocorrelation threshold, stabilizing the signal against regime-induced flip-flops.

## Insights used
- strategy_mutation[harmful][high]: Turnover is too high (29.1) compared to the sub-10 target for slow signals. High turnover penalty (0.073) drags fitness down. Increase DECAYLINEAR windows beyond 240 to improve autocorrelation (currently 0.889).
- strategy_mutation[beneficial][high]: Martin_recency is negative (-1.95), indicating poor drawdown management. The 252-day volatility adjustment is too slow. Introduce a faster 20-bar realized volatility component to penalize sudden price spikes immediately.

## Concrete changes from the parent
1. **Extended recursive smoothing windows to 360/480 bars using DECAYLINEAR to enforce longer-term signal persistence.** — Increasing smoothing windows reduces high-frequency noise and lowers signal turnover, helping bring the lag-1 rank autocorrelation closer to the 0.9 target to minimize the turnover regularizer.
2. **Replaced 252-bar volatility adjustment with a faster 20-bar rolling standard deviation of returns.** — A faster volatility filter provides immediate penalization of high-volatility spikes, which should improve the Martin ratio and drawdown recovery by reducing exposure to volatile, deteriorating price action.

