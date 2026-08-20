# Factor `7d0676b5` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`99d3fc93`; explore=`b105833e`; inspirations=`598c0f6a`, `15127cf0`

## Why this mutation
The previous lineage shows that linear combinations of volume-price indicators with long decay windows (105 days) suffer from high autocorrelation (0.984) and vanishing RankIC. I am replacing the slow, noisy macro-correlation with a higher-frequency 'gap-reversal' anomaly, as suggested by the insights, and re-normalizing using a robust intraday microstructure spread (Corwin-Schultz) to improve signal quality.

## Insights used
- The signal has a vanishing IC (RankIC -0.0031) and high autocorrelation (0.954). The current microstructure/volume mechanism is too slow to capture residual alpha. Shift mechanism to higher-frequency intraday gap-reversal anomalies.
- The factor lacks liquidity-related microstructure logic. Introduce Amihud illiquidity or Corwin-Schultz spread estimation to penalize names with high transaction costs, improving fitness beyond purely price-based residuals.

## Concrete changes from the parent
1. **Replaced slow price-volume trend-following with a gap-reversal anomaly; specifically using current-day return vs overnight gap sign.** — Moving from low-frequency trends to gap-reversals targets documented mean-reversion anomalies which are more persistent in MOEX, replacing the vanishing IC signal with a higher-frequency, higher-conviction alpha.
2. **Integration of a Corwin-Schultz spread proxy as a liquidity penalty; specifically (log(high/low)^2) normalized by current turnover.** — High transaction costs are a drag on the beta-neutral book. Penalizing illiquid names explicitly using high/low range data improves the selection quality of the long-short book.

