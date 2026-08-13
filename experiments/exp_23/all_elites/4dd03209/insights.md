# Factor `4dd03209` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cf3d1828`; explore=`0150167a`; inspirations=`e788db0b`, `94d2da63`

## Why this mutation
This mutation preserves the successful idiosyncratic residual momentum core from Parent 1 while addressing the identified weaknesses in turnover, volatility scaling, and style correlation. By replacing the extreme inverse-volatility scaling with a stable ZSCORE and incorporating liquidity-adjusted volume metrics (Amihud-style) inspired by the exploration-space, we increase mechanism independence and improve signal stability.

## Insights used
- turnover_reduction
- volatility_scaling
- mechanism_diversification

## Concrete changes from the parent
1. **Increased signal smoothing by extending DECAYLINEAR window from 20 to 60 days.** — This directly targets the high turnover (43.7) and low rank_autocorr_raw (0.963) identified in the lineage, allowing the factor to maintain its structural edge while significantly lowering transaction costs.
2. **Replaced inverse Parkinson volatility scaling with a standardized ZSCORE of the inverse Parkinson range.** — The original 1/(parkinson + 1e-9) was prone to extreme outliers in low-volatility regimes. Standardizing the signal prevents these extremes from dominating the daily cross-section.
3. **Introduced an Amihud-style liquidity-adjusted momentum component.** — By normalizing residual momentum by trailing volume, the factor gains sensitivity to microstructure frictions, reducing style correlation with pure momentum (style_max_corr 0.726).

