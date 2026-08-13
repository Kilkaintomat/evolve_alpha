# Factor `3e2c0f94` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e2df3fed`; explore=`704d4035`; inspirations=`c03d8f02`, `31db0be0`

## Why this mutation
The parent program suffers from excessive persistence (autocorr 0.997), leading to stale signals. By incorporating an overnight gap component and replacing static linear weights with a conditional liquidity-volume interaction, I aim to improve responsiveness to short-term anomalies while maintaining robust long-only stability.

## Insights used
- mechanism_expansion][beneficial][high]: The signal currently ignores overnight gaps. Incorporating (open/close - 1) as a separate component could provide a distinct, non-correlated source of alpha beyond the 60-day continuous momentum trend.
- strategy_mutation][harmful][high]: The 60-day EMA on the signal creates excessive smoothing (autocorr 0.997) leading to high decay horizon (40 bars). Reduce smoothing window or switch to adaptive decay to improve responsiveness.
- strategy_mutation][fragile][high]: The factor relies on simple rank-averaging of momentum and volume. Introducing a cross-sectional interaction (e.g., RANK(mom) * RANK(norm_vol)) might better capture the liquidity-conditioned momentum effect.

## Concrete changes from the parent
1. **Integrated an overnight gap component and introduced a multiplicative liquidity-momentum interaction.** — Adding the overnight gap captures short-term sentiment distinct from the 60-day trend, while multiplicative interaction between momentum and abnormal volume prioritizes momentum reinforced by liquidity, moving away from simple additive rank averaging.
2. **Reduced smoothing window and moved to a non-linear rank-based signal construction.** — Lowering the EMA window from 60 to 40 reduces signal latency (addressing the 0.997 autocorrelation), and using signed powers on component ranks amplifies the impact of top-decile names in the cross-section.

