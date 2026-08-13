# Factor `58dba733` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0d26eac4`; explore=`9ec0c09e`; inspirations=`a088ff50`, `4ff55f8a`

## Why this mutation
I will stabilize the factor by increasing the smoothing horizon to reduce turnover and noise, while incorporating a macro-sensitive term to capture regime-dependent risk. By normalizing components before interaction, I aim to prevent single-component dominance and improve the overall tail behavior of the beta-neutral book.

## Insights used
- The signal is too stable (autocorr 0.997), leading to high ic_decay_horizon (39.7). Reduce DECAYLINEAR window from 90 to 20-30 to increase signal responsiveness and improve rank_icir.
- The composite signal (flow + gap) * abnormal_vol / vol_adj mixes different scales. Normalize individual components (RANK or ZSCORE) before summation to prevent one term from dominating the cross-section.
- Introduce a macro-tilt interaction. Multiply the residual factor by the 20-day trend of USDRUB to capture currency-sensitive regime shifts, common in the MOEX universe.

## Concrete changes from the parent
1. **Normalized signal components using RANK before aggregation.** — Summing raw values with different scales (e.g., correlations, return gaps, volume ratios) leads to unbalanced signals where one term dominates. Standardizing each component via RANK ensures equal information contribution.
2. **Integrated a 20-day USDRUB trend macro-tilted factor.** — MOEX stocks are often sensitive to exchange rate fluctuations. Multiplying by the sign of the currency trend helps the beta-neutral book adjust its stance during currency-driven regime shifts.
3. **Adjusted signal decay window to 45 bars.** — Balancing signal responsiveness (to improve RankICIR) and turnover costs (to maintain Martin ratio stability). 45 bars provides a middle ground compared to previous 90-bar and 20-bar extremes.

