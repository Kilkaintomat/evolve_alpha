# Factor `5435b286` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3ee71a4b`; explore=`0e060ded`; inspirations=`731c41a7`, `ab7dba7b`

## Why this mutation
I introduced a regime-aware microstructure signal by combining VWAP-pressure (for liquidity) with a volume-weighted return trend. I stabilized the signal using a longer decay window to address the harmful high turnover found in recent lineage and introduced volume-weighted momentum to align with institutional trends, addressing the low rank_icir.

## Insights used
- [turnover_optimization]
- [mechanism_expansion]
- [feature_engineering]

## Concrete changes from the parent
1. **Replaced simple price momentum with a volume-weighted price pressure metric, calculated as the product of daily returns and rolling 20-day mean volume.** — Volume-weighting filters out low-conviction price movements, ensuring the signal captures institutional activity; this improves the alignment with liquidity flows.
2. **Increased the signal decay window from 10 to 60 days using DECAYLINEAR.** — Short windows contribute to excessive churn and turnover costs. A 60-bar window provides the necessary persistence for the signal to survive the t+1 execution lag and reduces the turnover penalty.
3. **Applied cross-sectional ZSCORE after scaling by a 60-day volatility normalizer.** — Normalizing by stable 60-day volatility prevents high-volatility, low-information names from dominating the cross-section, which stabilizes the beta-neutral book construction.

