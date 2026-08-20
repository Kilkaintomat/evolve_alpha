# Factor `08b5c96b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f2c5f967`; explore=`27ea3e8d`; inspirations=`1f2a17b6`, `84cffe73`

## Why this mutation
Increased the smoothing span to reduce the high turnover penalty observed in the lineage, while introducing a non-linear Parkinson volatility scaling to better normalize risk. By replacing the hard sigmoid regime gate with a TS_RANK, we improve signal robustness and eliminate sensitivity to fixed macro thresholds.

## Insights used
- turnover_optimization
- mechanism_expansion
- threshold_tuning

## Concrete changes from the parent
1. **Increased signal smoothing EMA span from 60 to 120 and switched from linear to non-linear normalized Parkinson volatility scaling.** — Extending the EMA span directly addresses the high turnover penalty (turnover_reg=0.135) by reducing autocorrelation noise, while non-linear scaling of volatility helps prevent volatile names from dominating the cross-section too aggressively.
2. **Replaced hard-threshold sigmoid regime gating on USDRUB trends with TS_RANK based dynamic scaling.** — Hard thresholds create brittle decision boundaries that fail in shifting regimes; using a rolling rank makes the signal adaptive to the relative distribution of macro trends, improving consistent performance across different market phases.

