# Factor `e3cb5a34` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1a05e225`; explore=`342dcb53`; inspirations=`7d3c4c32`, `fdd691d9`

## Why this mutation
The parent had high signal turnover and inertia (autocorr 0.977) due to an overly long 90-day decay. I am reducing the decay window to improve recency-weighted RankICIR and introducing a distance-to-high metric to replace the momentum component, directly addressing the high style-correlation with standard momentum.

## Insights used
- High factor_autocorr_raw (0.977) and signal_turnover_ann (38.7) indicate excessive smoothing via DECAYLINEAR(90). Reduce smoothing window to increase information flow and improve recency-weighted RankICIR.
- Style_max_corr (0.814) is high, indicating significant overlap with standard momentum. Replace the SIGNEDPOWER(resid_ret, 0.5) residual momentum with a rank-based distance to the 252-day high.

## Concrete changes from the parent
1. **Shortened the DECAYLINEAR smoothing window to 30 days and replaced standard residual momentum with distance-to-rolling-high.** — Reducing the decay window forces the factor to capture alpha faster, reducing excessive inertia and improving tracking of recent market regimes. Using distance-to-high reduces style overlap with pure return-based momentum.

