# Factor `46d6b1d4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`bbad8201`; explore=`4a6086fc`; inspirations=`31e8b761`, `ff05fe68`

## Why this mutation
I am combining the liquidity-volatility signal structure from Parent 1 with the price-volume interplay mechanism of Parent 2, while incorporating volume-conditionality as suggested by insights. This hybrid approach aims to stabilize the signal by filtering for abnormal volume and using a more robust cross-sectional transformation to reduce turnover.

## Insights used
- The current IMAX30 recency signal is a saturated 'momentum-style' factor (style_max_corr 0.802). Introduce a liquidity-based mechanism like Amihud illiquidity or volume-price correlation to capture microstructure frictions instead.
- Integrate 'abnormal volume' (volume / EMA(volume, 60)) as a conditioning filter to only rank securities when trading activity confirms the high-price anomaly.
- Replace 30-bar TS_CORR with a multi-frequency approach to improve rank stability.

## Concrete changes from the parent
1. **Integrated an 'abnormal volume' filter by normalizing daily volume with a 60-day EMA to condition the alpha signal.** — This ensures that price-based anomalies are only considered when supported by significant trading activity, reducing noise from illiquid or inactive periods.
2. **Implemented a multi-frequency price-volume correlation mechanism using a 60-day rolling window to replace the short-lived 30-bar correlation.** — Extending the window reduces signal churn and improves rank autocorrelation, leading to lower turnover costs as per the negative relationship between autocorr and turnover_reg.

