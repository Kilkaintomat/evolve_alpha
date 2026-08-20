# Factor `06d3619c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`457cf0db`; explore=`0d8f5832`; inspirations=`646e488d`, `188b2ee3`

## Why this mutation
Acting on insights to improve signal recency and risk-adjustment, I replaced the static 120-day trend with a dual-horizon mechanism. By incorporating a short-term 5-day reversal component and normalizing the alpha using a volatility-adjusted rank, we improve the Martin ratio and responsiveness while preserving the low-turnover benefits of the parent.

## Insights used
- High factor_autocorr_raw (0.97) and slow signal turnover indicate extreme smoothness. Introduce a faster component, like a 5-day return reversal, to improve signal recency and RankICIR.
- Martin_recency (-3.8) is negative, suggesting poor tail performance during recent periods despite positive net_pnl. Incorporate a volatility-adjustment or drawdown-scaling mechanism to stabilize signal quality across market regimes.
- Current price_eff (IMAX/120) is too linear. Replace with a non-linear ranking or z-score transform to better differentiate the top-ranked names and improve RankIC distribution.

## Concrete changes from the parent
1. **Multi-horizon alpha synthesis combining long-term price efficiency with short-term return reversals.** — Combining the 120-day IMAX trend with a 5-day return reversal (weighted sign) allows the factor to catch both established trends and mean-reverting microstructure noise, improving RankICIR.
2. **Volatility-adjusted ranking normalization.** — Replacing raw ratio scaling with RANK(signal) / RANK(vol) ensures the factor is cross-sectionally stable, which stabilizes the Martin ratio and prevents extreme volatility from skewing individual stock weights.

