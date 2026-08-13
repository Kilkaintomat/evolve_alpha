# Factor `5cf624b2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`99f1e5af`; explore=`091440ba`; inspirations=`4f08f7e3`, `28430cd5`

## Why this mutation
The mutation combines the high-IC microstructure mechanisms of Parent 1 with the robust beta-neutralization and liquidity-flow logic found in Parent 2. By replacing the brittle, high-turnover DECAYLINEAR(60) with a more stable, volume-weighted conviction measure and a smoother EWMA mechanism, we expect to improve the martin_recency and reduce turnover costs.

## Insights used
- The signal uses a 60-day EMA smoothing, which results in a high factor_autocorr_raw (0.968). While stable, this likely causes excessive lag and hurts the martin_recency (-4.31).
- Replace the simple 20-day reversal with a volume-weighted reversal to capture microstructure friction more effectively as per the diversity guidelines.
- Incorporate intraday gap behavior (open - prev_close). Current microstructure signal only uses (c/o)-1.0. Adding overnight return dynamics can improve the information horizon (currently 18.2 bars).

## Concrete changes from the parent
1. **Replaced simple 20-day rank reversal with a volume-weighted intraday gap and drift interaction.** — Volume-weighted signals capture institutional conviction more effectively than unweighted price reversals, reducing the noise associated with low-liquidity trades.
2. **Implemented EMA(20) smoothing for volatility scaling and signal normalization.** — Smoothing the volatility denominator prevents extreme signal spikes during volatility clusters, which improves the factor's stability in the beta-neutral book.

