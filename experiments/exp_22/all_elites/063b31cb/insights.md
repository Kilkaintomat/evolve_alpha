# Factor `063b31cb` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0ec27c92`; explore=`8a0e856e`; inspirations=`f12b1ff4`, `3e3ab1af`

## Why this mutation
The existing strategy suffered from excessive smoothing and inconsistent performance (low Martin_recency). I am moving to a more responsive, microstructure-heavy mechanism by replacing the 60-bar smoothing with a 5-bar decay, injecting Amihud illiquidity to capture transaction friction, and using rank-based product interactions to prevent signal cancellation.

## Insights used
- High factor_autocorr_raw (0.978) and signal_turnover_ann (37.4) suggest excessive smoothing.
- Integrate a microstructure-based component like Corwin-Schultz spread proxy or Amihud illiquidity to capture transaction cost friction directly in the signal.
- Martin_recency (-1.575) is poor, indicating inconsistent performance across historical blocks.

## Concrete changes from the parent
1. **Replaced slow 60-bar DECAYLINEAR smoothing with a short-horizon 5-bar decay and integrated Amihud-style illiquidity.** — High autocorrelation and turnover regularizer penalties suggest the signal was too stagnant. A shorter decay window allows for faster capture of transient microstructure alphas, while the Amihud component adds a source of friction-based return that is historically robust.
2. **Switched from additive component combination to a multiplicative/rank-based interaction logic.** — Additive signals often suffer from component cancellation. Using multiplicative interactions ensures that anomalies only fire when multiple conditions (e.g., liquidity shock AND price trend) are satisfied, reducing noise and improving signal conviction.

