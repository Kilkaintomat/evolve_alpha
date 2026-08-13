# Factor `9b2cbdbe` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9024d363`; explore=`02a34234`; inspirations=`1e725c2a`, `bb5d19a1`

## Why this mutation
I am addressing high turnover by replacing multiplicative sign-unstable interactions with additive, rank-based normalization, and introducing a non-linear volume clipping mechanism. This stabilizes the signal while preserving the regime-sensitive macro-tilt and microstructure divergence components identified as beneficial.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is too high (45.8 vs target <10). DECAYLINEAR(30) is too short for a slow mechanism. Increase smoothing window to 60-120 bars to lower rank autocorrelation and turnover costs.
- [signal_mechanics][harmful][high]: Factor core (fitness_core -2.31) is dragged by multiplicative signals (div * vol * macro). Multiplicative interaction makes signs unstable. Replace with additive combination or rank-based sign alignment to stabilize.
- [signal_mechanics][fragile][medium]: Abnormal volume (volume/adv60) is highly volatile. Apply a non-linear mapping like LOG(abn_vol) or a clipped rank to prevent extreme volume events from dominating the cross-sectional ranking.

## Concrete changes from the parent
1. **Replaced multiplicative signal aggregation with additive z-score normalization and clipped abnormal volume.** — Multiplicative signals often cause sign-instability when individual components cross zero; additive z-scoring ensures relative weighting stability before cross-sectional rank-based selection.
2. **Increased signal smoothing window from 30 to 120 bars.** — Aggressive smoothing dramatically reduces signal turnover, aligning the factor's duration with the 126-bar block fitness evaluation and lowering the turnover penalty.

