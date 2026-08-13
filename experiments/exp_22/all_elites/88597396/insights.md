# Factor `88597396` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6aea9453`; explore=`5d94bf87`; inspirations=`292e1332`, `173f890f`

## Why this mutation
Increased signal persistence by replacing volatile raw components with ranked transformations and stabilizing the multiplicative interaction with a robust range-based volatility normalization. Added a rank-based microstructure filter to reduce churn, directly addressing the excessive turnover penalty observed in the lineage.

## Insights used
- High factor_autocorr_raw (0.977) indicates excessive persistence. The 20-bar EMA smoothing is too slow, causing turnover regularizer penalties. Decrease EMA window or introduce a faster mean-reverting component.
- Parkinson Volatility (h/l) is used as a linear penalty, but without normalization across the cross-section. Use ZSCORE(parkinson_vol) to ensure the risk penalty is scale-invariant and properly weighted against momentum.
- The momentum signal (adj_c - SHIFT) / val uses raw val as a denominator. This likely creates outliers and unstable factor values. Replace with RANK(val) or log(val) to improve cross-sectional robustness.

## Concrete changes from the parent
1. **Standardized non-robust denominators by replacing raw values with cross-sectional ranks; specifically replaced the volume denominator in momentum with RANK(volume).** — Raw volume measures fluctuate wildly across different market environments; rank-based scaling ensures the factor is insensitive to scale and improves cross-sectional stability.
2. **Normalized risk penalties using cross-sectional ZSCORE to ensure scale invariance; applied this to the Parkinson volatility component.** — Linear volatility components often dominate the signal in high-volatility regimes; Z-scoring constrains the penalty to a stable range across the cross-section.
3. **Introduced a faster mean-reverting component and reduced the EMA smoothing window to 10 bars.** — Faster responsiveness reduces the lag between price moves and signal generation, improving RankICIR and reducing the persistence penalty (turnover_reg).

