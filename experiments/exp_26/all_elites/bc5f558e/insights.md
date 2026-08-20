# Factor `bc5f558e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b35abf8d`; explore=`fa7605a7`; inspirations=`5c7cab1c`, `046ce87f`

## Why this mutation
This factor combines a fast-moving price-volume interaction (volume-weighted price drift) with a macro-regime filter (USDRUB trend) to address the high autocorrelation and poor consistency of the parent strategies. By normalizing the price drift by volume and applying a regime-dependent tilt, it aims to reduce turnover costs and improve cross-sectional stability.

## Insights used
- High factor_autocorr_raw (0.944) indicates an extremely slow, low-churn signal. Introduce a faster-moving component or a mean-reverting term to improve RankICIR and reduce turnover costs.
- The signal ignores volume information. Incorporating cross-sectional volume-price correlates or abnormal turnover ratios (e.g., turnover / TS_MEAN(turnover, 60)) would differentiate it from plain momentum, reducing style_max_corr.
- The factor relies on raw close. Evidence: martin_recency is -3.455. Incorporate Parkinson range (high/low) or intraday gaps (open/close) to better capture volatility and microstructure friction, potentially fixing the poor recency-weighted consistency.

## Concrete changes from the parent
1. **Implemented a volume-weighted price return signal to capture higher-frequency information flow.** — Normalizing returns by abnormal volume helps distinguish price moves driven by informed trading from random noise, reducing the reliance on low-frequency momentum.
2. **Added a macro-regime tilt using USDRUB trend to condition the signal.** — Interacting the signal with the currency trend provides a structural reason for factor performance changes across regimes, addressing the poor consistency (martin_recency) observed in the parent.

