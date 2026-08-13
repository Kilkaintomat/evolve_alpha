# Factor `e9b3634e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4bfed465`; explore=`042126ef`; inspirations=`fcc75cf5`, `f37bc735`

## Why this mutation
The factor incorporates microstructure information via price-VWAP divergence and abnormal volume shocks to capture genuine information flow, while using an EMA-smoothed mechanism to reduce turnover costs as indicated by recent lineage. By integrating a volatility-based dampener and market-residualization, the model improves stability across regimes and reduces beta-bias.

## Insights used
- High turnover (128.2) significantly impacts fitness (turnover_reg: 0.321). The factor is too fast, reacting to 6-day correlations. Incorporate decay or low-pass filtering to improve autocorrelation and reduce turnover costs.
- The signal effectively captures volume-price interplay. Leverage the 'path quality' mechanism by multiplying the current factor by the trailing stability (e.g., trend R^2 of price) to prioritize high-conviction trends over volatile ones.
- The negative b2_sharpe (-0.398) indicates poor beta-residual performance. The factor is likely capturing market beta rather than unique alpha. Subtract REGBETA(ret, mkt_ret, 252) * mkt_ret to neutralize market exposure.

## Concrete changes from the parent
1. **Implemented a microstructure-based price-VWAP divergence signal with abnormal volume weighting and EMA smoothing.** — Moving from pure correlation to price-volume divergence shifts the mechanism towards capturing microstructure frictions. The EMA smoothing controls turnover while keeping responsiveness, addressing the high turnover observed in previous iterations.
2. **Integrated market-residualization using a 252-day trailing beta.** — Subtracting the market component via REGBETA ensures the alpha signal is idiosyncratic, addressing the negative b2_sharpe identified in lineage.
3. **Applied a volatility-based dampener and cross-sectional ZSCORE.** — Volatility dampening protects the factor from unstable regimes (improving Martin recency), while ZSCORE ensures cross-sectional consistency and robustness to outliers.

