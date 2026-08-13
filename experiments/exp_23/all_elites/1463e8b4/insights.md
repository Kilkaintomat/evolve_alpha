# Factor `1463e8b4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8a2b5977`; explore=`a32123a4`; inspirations=`ceae14c8`, `0c594d75`

## Why this mutation
I introduced a regime-aware microstructure mechanism by combining intraday gaps with flow pressure and rescaling by Parkinson range volatility. This exploits the beneficial insights regarding microstructure efficiency while correcting the rigid, high-turnover decay parameters identified in the lineage.

## Insights used
- strategy_mutation
- threshold_tuning
- strategy_mutation

## Concrete changes from the parent
1. **Reduced smoothing window and applied ZSCORE normalization to volatility scaling; specifically changed DECAYLINEAR from 120 to 30 days and ZSCORE-scaled the Parkinson range volatility.** — High turnover was driven by excessive smoothing (120 days) and unscaled volatility components. Reducing the decay window increases responsiveness to current market phases, while ZSCORE normalization ensures volatility-scaling components remain distributionally consistent.
2. **Introduced multiplicative gap-flow interaction; specifically multiplied (O/C-1) and (C/VWAP-1) before ranking.** — Additive signals often capture noise; multiplying signed components ensures that we only prioritize stocks where both overnight jump risk and intra-day flow pressure align in direction, enhancing conviction.

