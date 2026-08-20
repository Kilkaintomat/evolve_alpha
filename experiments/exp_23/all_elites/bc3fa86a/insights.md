# Factor `bc3fa86a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fcc75cf5`; explore=`6303431d`; inspirations=`e7439d5d`, `1cee4f4d`

## Why this mutation
I am introducing a macro-conditional shift by incorporating USDRUB correlation to reduce the signal's high style correlation and replace the rigid long-term trend component. This preserves the proven microstructure VWAP-spread mechanism while diversifying the alpha source to address the observed style crowding.

## Insights used
- The signal has high persistence (autocorr 0.972) but high turnover (43.4).
- Current style_max_corr is high (0.958), indicating a momentum/reversal clone.
- The trend component (c/SMA(200)-1) is a common momentum variant. Replace with a macro-conditional tilt like USDRUB

## Concrete changes from the parent
1. **Replaced the 200-day SMA trend component with a rolling correlation between stock returns and USDRUB changes.** — The original trend component caused style-crowding (high correlation to momentum). A macro-conditioned tilt provides an idiosyncratic alpha source that is less correlated with standard price-momentum factors.
2. **Reduced EMA smoothing window from 45 days to 25 days and applied Rank normalization on the volume liquidity filter.** — A 45-day window was too slow for the current market, causing lost alpha; the 25-day horizon balances responsiveness with the turnover regularizer. Early-stage Rank normalization prevents volume spikes from distorting the signal.

