# Factor `7ecb5a27` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d6a9c5f3`; explore=`eb0abf12`; inspirations=`36fa4cd4`, `18df6185`

## Why this mutation
The factor currently suffers from high turnover and inconsistent performance (negative Martin ratio). I introduced a macro-regime conditioning based on USDRUB trends and switched to a Garman-Klass volatility measure to improve signal stability, while extending the decay window to satisfy turnover constraints.

## Insights used
- mechanism_design
- turnover_tuning
- signal_refinement

## Concrete changes from the parent
1. **Replaced Parkinson range volatility with Garman-Klass volatility for more robust signal normalization.** — Garman-Klass uses open/close prices in addition to high/low, providing a more stable and efficient volatility estimate, reducing the noise sensitivity that was hurting the factor's consistency.
2. **Introduced USDRUB-trend macro conditioning for the regime mask.** — Conditioning the factor on the macro environment (FX trend) helps adapt the alpha signal to systemic shifts in liquidity and risk appetite, addressing the inconsistent performance observed in different market epochs.
3. **Increased the DECAYLINEAR smoothing window to 252 bars.** — A longer information horizon is necessary to lower the signal turnover (currently at ~33.4) toward the 10x range, reducing the turnover regularizer and improving overall fitness.

