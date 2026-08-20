# Factor `3da2e1a0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`50543880`; explore=`cb4dd125`; inspirations=`15279d1a`, `924066da`

## Why this mutation
This evolution combines the robust Volume Pressure mechanism (Parent 2) with a volatility-scaling term (Parkinson Range) and a market-beta residualization to address the high style-correlation and low Martin ratio. By normalizing the final factor with RANK, we ensure cross-sectional dispersion while reducing the impact of extreme volume spikes.

## Insights used
- The current Volume Pressure mechanism is a clone-prone style (style_max_corr=0.85). Introduce structural diversity by replacing price-based volume partitioning with liquidity-adjusted metrics like Amihud or turnover-volume correlation to lower style correlation.
- Implement a 'gap' component using (open - close.shift(1)) to capture overnight information, as the current factor ignores intraday vs overnight decomposition, which is a rich independent anomaly source.
- The current signal relies on volume conditioned by price direction. Add a market-beta residualization (REGBETA) to the factor itself to ensure the ranking captures stock-specific skill rather than market-wide volume trends.

## Concrete changes from the parent
1. **Integrated an overnight gap component and Parkinson volatility scaling into the volume-pressure mechanism.** — Adding (open - close.shift(1)) captures overnight information overlooked by pure daily volume metrics, while Parkinson volatility scaling penalizes volatile/noisy breakouts, improving signal quality and consistency.
2. **Applied cross-sectional beta-residualization to the final factor.** — Residualizing against market returns ensures the ranking methodology prioritizes security-specific alpha rather than market-wide trends, improving performance in beta-neutral regimes.

