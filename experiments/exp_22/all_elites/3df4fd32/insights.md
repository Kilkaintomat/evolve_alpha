# Factor `3df4fd32` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`4adcf804`; explore=`9f6deabd`; inspirations=`c685422c`, `78f396d3`

## Why this mutation
This model abandons the saturated momentum/slope space by integrating microstructure price-volume divergence (VWAP vs Close) with macro-regime sensitivity (USDRUB return correlation). This shift targets lower style correlation and higher informativeness by focusing on liquidity-based frictions rather than raw price trends.

## Insights used
- Current mechanism is a standard 20-day momentum (SMA_CN(SHIFT(ret_20, 1), 20)). Style correlation (0.829) is high. Replace with a liquidity-conditioned reversal mechanism to reduce style crowding and improve RankIC.
- The current SLOPE_T(c, 20) is a slow-moving price trend proxy. High factor_autocorr_raw (0.946) indicates a crowded momentum-like niche. Shift toward high-frequency microstructure dynamics like VWAP-price divergence.
- Integrate volume-price correlation or abnormal turnover (e.g., volume/SMA_CN(volume, 60)) to capture microstructure frictions and improve alpha diversity.

## Concrete changes from the parent
1. **Implemented a microstructure-based divergence indicator between VWAP and Close, normalized by price volatility.** — VWAP divergence captures liquidity-driven price pressure that is often mispriced in momentum-saturated models. Normalizing by volatility ensures the signal is robust to regime-shifting market conditions.
2. **Incorporated a macro-sensitivity interaction factor conditioning the signal on the recent trend of USDRUB.** — Conditioning on macro variables (USDRUB) provides a structural reason for return persistence that momentum variants lack. This diversification helps lower the style_max_corr by moving away from purely univariate price features.

