# Factor `0659f154` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1e5a6eba`; explore=`5770d541`; inspirations=`495e4c36`, `ed9ef467`

## Why this mutation
Acting on high turnover and poor Martin ratio, I introduced an adaptive volatility-of-volatility gate to curb noise and extended the liquidity smoothing window. Blending the proven lead-lag alpha with a more stable, regime-aware volatility filter should improve consistency and tail-risk management.

## Insights used
- turnover_regularization high: Signal turnover (121) is too high, leading to significant penalty (0.303). The signal is overly reactive; increase decay/window lengths in trend and micro_reversion to stabilize the ranking.
- performance_gap high: B2 net PnL (1.1) significantly outperforms long-only (0.8), indicating the factor captures style-neutral skill, but Martin ratio (-4) suggests high inconsistency. Add volatility-of-volatility gating to improve tail performance.

## Concrete changes from the parent
1. **Implemented a dual-stage volatility-of-volatility gate using rolling Parkinson ranges and their standard deviation to dampen signals during periods of regime instability.** — By scaling the signal by the inverse of the recent volatility-of-volatility, we aggressively reduce exposure to assets experiencing transient, chaotic price fluctuations, addressing the poor Martin ratio and improving tail performance.
2. **Replaced the 20-bar rolling median Amihud with a 60-bar EMA for liquidity smoothing.** — The 20-bar median was overly reactive to ephemeral liquidity events; switching to a 60-bar EMA provides a more persistent estimate of liquidity friction, reducing unnecessary signal turnover.

