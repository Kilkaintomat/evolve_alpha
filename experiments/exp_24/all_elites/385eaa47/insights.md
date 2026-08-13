# Factor `385eaa47` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7095635a`; explore=`de59b3b4`; inspirations=`791e5f0d`, `7fd95992`

## Why this mutation
Acting on high-severity insights about signal decay and turnover, I replaced the rigid 60-day DECAYLINEAR with a longer, more stable 252-day window and introduced a liquidity-adjusted lead-lag mechanism to target the missing market-beta anomaly. The regime mask was smoothed from tanh to a 60-day EMA of market momentum to reduce volatility in signal activation, directly addressing the low Martin ratio and high turnover.

## Insights used
- The signal decay horizon is too short (1.0 bar), causing high turnover (54.4) and eroding net fitness. The 60-day DECAYLINEAR smoothing is insufficient against the noisy component inputs.
- Introduce a liquidity-adjusted cross-sectional lead-lag factor by correlating security returns with lagged market returns (REGBETA residuals). This targets the market-beta lag anomaly not currently present.
- The policy_bias (regime_mask) is volatile. Replace with a slower-moving... EMA of the market trend to stabilize the signal during transitions.

## Concrete changes from the parent
1. **Extended signal smoothing duration to 252 bars and shifted to a more robust EMA-based regime mask.** — Increasing the decay horizon significantly lowers the annual turnover regularizer penalty, which was identified as a major fitness drain in the lineage. Stabilizing the regime mask reduces signal oscillation during market noise.
2. **Incorporated a liquidity-adjusted lead-lag factor using REGBETA residuals.** — This introduces a structural anomaly that was missing (beta-lag), diversifying the alpha source and reducing the style correlation with plain momentum.

