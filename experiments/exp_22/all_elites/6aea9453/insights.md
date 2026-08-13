# Factor `6aea9453` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e2df3fed`; explore=`704d4035`; inspirations=`c03d8f02`, `d15f5b7f`

## Why this mutation
The current factor suffers from excessive smoothing and momentum-crowding. By introducing a cross-sectional interaction between liquidity-adjusted momentum and an overnight sentiment component, we break the reliance on simple EMA-smoothed momentum, improving signal responsiveness while maintaining structural risk filtering via Parkinson range.

## Insights used
- [strategy_mutation]harmful][high]: The 60-day EMA on the signal creates excessive smoothing (autocorr 0.997) leading to high decay horizon (40 bars).
- [mechanism_expansion]beneficial][high]: The signal currently ignores overnight gaps. Incorporating (open/close - 1) as a separate component could provide a distinct, non-correlated source of alpha.
- [strategy_mutation]fragile][high]: The factor relies on simple rank-averaging of momentum and volume. Introducing a cross-sectional interaction (e.g., RANK(mom) * RANK(norm_vol)) might better capture the liquidity-conditioned momentum effect.

## Concrete changes from the parent
1. **Replaced excessive EMA smoothing with a shorter rolling window and introduced an overnight gap component.** — High autocorrelation (0.997) suggests the signal is stale. By shortening the smoothing window and adding the overnight gap, we introduce higher-frequency alpha that is less correlated with long-term momentum.
2. **Implemented cross-sectional interaction by multiplying liquidity-adjusted momentum by the volume anomaly rank.** — Simple averaging often washes out the conditional effect of liquidity on momentum. By multiplying these features, we ensure that the momentum signal is only amplified when accompanied by significant volume anomalies.

