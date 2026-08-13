# Factor `0a1bef1a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`487d579e`; explore=`a992fb1b`; inspirations=`d1e3ce01`, `8eeb46bf`

## Why this mutation
The mutation replaces a high-churn, volatile daily-range noise signal with a persistent, liquidity-conditioned VWAP-relative pricing mechanism. By integrating VWAP pressure with a smooth turnover-decay filter and sign-inversion, this structure targets both the negative rank IC and the excessive turnover observed in the parent.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_reduction][fragile][high]
- [policy_bias][beneficial][medium]

## Concrete changes from the parent
1. **Integrated VWAP-relative pricing with liquidity-based signal filtering to capture institutional price pressure.** — Replacing raw candle range with (close/vwap - 1) captures actual execution pressure. Smoothing this signal via an EMA reduces noise-driven turnover, which is critical since the parent signal had an information decay of only 1 bar.
2. **Implemented a liquidity-gated signal decay mechanism to dampen churn.** — The parent had a signal turnover of 215, making it unviable. Using an EMA(10) instead of a raw daily signal forces the mechanism to focus on persistent trends, reducing the regularizer drag.
3. **Flipped the sign of the alpha signal and applied a Z-score cross-sectional normalization.** — Given the negative RankIC of the parent (-0.0185), flipping the signal sign aligns the expectation with the observed empirical return, and Z-scoring ensures robustness across the cross-section.

