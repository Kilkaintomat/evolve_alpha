# Factor `8f02a529` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cd1c53fa`; explore=`1b982cbd`; inspirations=`62849368`, `2313b27b`

## Why this mutation
Combining microstructure price-VWAP deviation with liquidity-weighted abnormal volume to capture persistent trading pressure, while utilizing decay-weighted rolling statistics to improve adaptivity and reduce signal turnover.

## Insights used
- High signal turnover (138.3) significantly penalizes fitness via 0.346 turnover_reg. The current signal is too fast; increase smoothing windows in DECAYLINEAR to improve autocorrelation and reduce execution costs.
- The VWAP-price deviation signal is dominated by price-vol correlation. Incorporate a new mechanism like 'abnormal volume' (volume / SMA(volume, 60)) to capture liquidity-based pressure independent of price movement.
- The vwap_dev uses a fixed 20-bar std for normalization. This makes the signal sensitive to volatility regimes. Use a decay-weighted rolling standard deviation (DECAYLINEAR) for a more adaptive lookback.

## Concrete changes from the parent
1. **Implemented adaptive volatility-normalized microstructure pressure using decay-weighted rolling standard deviation.** — Replacing fixed-window standard deviation with decay-weighted rolling statistics allows the factor to normalize its signal based on recent volatility regimes, making the alpha more robust to changing market conditions.
2. **Integrated an abnormal volume component to normalize price pressure signals.** — Abnormal volume acts as a liquidity filter, helping to distinguish between meaningful price moves and noise-induced volatility, which directly addresses the signal decay and turnover penalties seen in prior generations.

