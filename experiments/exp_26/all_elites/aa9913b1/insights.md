# Factor `aa9913b1` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`84cffe73`; explore=`9ebba314`; inspirations=`39c17fc3`, `2550512d`

## Why this mutation
This mutation targets the excessive signal turnover (117.7) by increasing the recency window (IMAX 30 -> 60) and smoothing the volume anomaly, addressing the harmful turnover penalties identified in the lineage. By introducing a decay-linear weight on the path-quality signal, we aim to stabilize the ranking and reduce churn while maintaining the structural alpha provided by the path-quality constraint.

## Insights used
- The signal turnover (83.4) is inefficiently high compared to the slow-mechanism target (<10). Factor autocorrelation of 0.785 suggests frequent signal flipping. Increase EMA windows from 30 to 60+ to stabilize.
- The 30-day IMAX window is short, contributing to high turnover. Increasing the window length for recency computation may improve signal stability and decay horizon (currently 40.0).
- Explore 'path quality' metrics like Parkinson range volatility rather than simple VWAP divergence. The current IC decay (38.7 bars) indicates short-term noise dominates the signal efficacy.

## Concrete changes from the parent
1. **Increased the recency tracking window (IMAX) and volume smoothing window from 30/60 to 60/90 days respectively.** — This change reduces high-frequency noise and stabilizes the factor, aiming to push signal turnover down toward the target sub-10x range.
2. **Replaced simple volume anomaly with a decay-linear weighted ratio to refine signal-to-noise across regimes.** — Applying a DECAYLINEAR to components of the alpha blend dampens the sensitivity to recent liquidity spikes, leading to a more consistent ranking over time.

