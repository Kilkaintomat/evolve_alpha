# Factor `bf8bbfe2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`65233e62`; explore=`e8af3053`; inspirations=`64e7c772`, `2cafb9e4`

## Why this mutation
The existing MACD-style momentum factor suffers from high turnover and style crowding. This mutation replaces the price-based MACD with a microstructure-aware liquidity anomaly, specifically an abnormal turnover ratio, which decouples the factor from price momentum and improves signal decay kinetics.

## Insights used
- Introduce a cross-sectional liquidity anomaly. Use Amihud or Corwin-Schultz (High/Low) to compute signal alpha; these metrics frequently offer lower style correlation than momentum-based indicators currently employed.
- Shift to beta-residual returns by subtracting 250-bar rolling market beta, directly targeting the specific skill metric the harness evaluates.
- The signal turnover (29.9) is significantly higher than threshold (10x). Reducing the lag or smoothing the lookback windows in the SMA_CN chain can lower signal churn without sacrificing rank consistency.

## Concrete changes from the parent
1. **Replaced price-based MACD with a liquidity-anomaly mechanism: abnormal turnover ratio (current turnover / trailing 20-bar average turnover).** — This targets a non-price microstructure signal to lower style correlation (style_max_corr), shifting the focus from momentum to liquidity-driven information diffusion.
2. **Implemented beta-residualization for daily returns using a trailing 250-bar rolling beta.** — Subtracting market-correlated components improves the factor's alignment with the beta-residual return metric, which is the harness's primary assessment of stock-specific skill.
3. **Applied an adaptive smoothing decay to the signal using an exponentially weighted moving average.** — This reduces signal churn and improves the stability of the ranking, addressing the high signal turnover and autocorrelation observed in the parent factor.

