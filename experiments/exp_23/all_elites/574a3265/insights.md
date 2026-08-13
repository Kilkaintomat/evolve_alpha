# Factor `574a3265` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9005e974`; explore=`fc6242a1`; inspirations=`342929e0`, `3db72cb8`

## Why this mutation
The factor currently leans heavily on momentum and suffers from high style correlation and poor consistency. I introduced a 'Path Quality' mechanism based on proximity to rolling highs/lows and cross-sectional scaling of microstructure signals to improve alpha uniqueness and drawdown consistency, while maintaining the proven sigmoid liquidity filter.

## Insights used
- High style_max_corr (0.837) indicates the factor is a momentum derivative. Shift from momentum towards structural microstructure anomalies like Corwin-Schultz spread or Amihud liquidity-shock sensitivity to lower correlation.
- Introduce a path-quality mechanism using TS_MAX and TS_MIN to measure range-normalized proximity to recent highs/lows, capturing behavioral 'over-extension' rather than just residual momentum.
- The microstructure component (vwap_divergence) is a static linear term (-0.2 *). Cross-sectionally scale this by the rolling TS_STD of the divergence to prioritize high-conviction price-pressure anomalies.

## Concrete changes from the parent
1. **Implemented a 'Path Quality' indicator measuring price proximity to rolling extrema.** — By calculating the relative position of the price within its rolling 60-day high-low range, the signal captures over-extension and mean-reversion tendencies, providing a behavioral signal distinct from pure momentum.
2. **Cross-sectionally scaled the VWAP divergence component by its own rolling volatility.** — Static coefficients often over-weight noisy signals; weighting by the local standard deviation of the divergence ensures that the microstructure pressure component only dominates when the signal is high-conviction.

