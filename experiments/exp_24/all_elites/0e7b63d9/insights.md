# Factor `0e7b63d9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d1731c40`; explore=`3ad597cd`; inspirations=`791e5f0d`, `f447400e`

## Why this mutation
The original model suffered from high turnover and style correlation. I introduced a dynamic volatility-of-volatility penalty to fix the negative Martin ratio, integrated a macro-sensitive FX dampener to lower style correlation, and optimized the smoothing to reduce turnover while maintaining signal responsiveness.

## Insights used
- The signal has high rank autocorrelation (0.966) and moderate turnover (30.5). Reduce DECAYLINEAR window (120) to 63 or 21 to increase signal responsiveness and improve Martin ratio.
- The factor uses Amihud (ret/value) which is a strong microstructure signal. Integrate 'turnover' ratio as an additional denominator to further penalize stocks with high price impact per unit of volume.
- The factor has a high style_max_corr (0.771), indicating proximity to canonical momentum. Future mutations should incorporate macro-factors like USDRUB or oil (brent) to lower correlation with existing style anchors.

## Concrete changes from the parent
1. **Integrated an FX-based macro regime filter to dampen signal exposure during periods of high exchange rate volatility.** — High FX volatility frequently signals broader market fragility in the MOEX context; damping the signal during these phases reduces drawdown risks and helps decouple the factor from broad momentum style anchors.
2. **Replaced static constant denominators with dynamic volatility-based scaling using TS_STD and added a cross-sectional ZSCORE.** — Using dynamic volatility avoids rigid constant biases and improves robustness; ZSCORE normalization ensures the factor distribution remains stable and prevents outliers from dominating the ranking.

