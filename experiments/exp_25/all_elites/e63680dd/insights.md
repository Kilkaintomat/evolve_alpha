# Factor `e63680dd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`71e7c02f`; explore=`f03adbcc`; inspirations=`2f52a0ce`, `fbc06123`

## Why this mutation
The current alpha successfully captures liquidity-driven mean reversion but suffers from high turnover and sensitivity to volatility regimes. I am introducing a relative-strength component based on overnight gaps to diversify the signal mechanism and using a ZSCORE-based normalization inside the signal construction to ensure more robust, scale-invariant ranking.

## Insights used
- strategy_mutation: High factor_autocorr_raw (0.974) and low signal_turnover_ann suggest the signal is very slow. The EMA(60) smoothing is aggressive, potentially lagging behind microstructure changes. Reduce smoothing to improve RankIC/RankICIR.
- strategy_mutation: The signal uses (Close-VWAP)/Close, which captures intraday mean-reversion. Incorporate overnight gaps (Close_t-1 to Open_t) to add a distinct mechanism outside pure intraday liquidity pressure.
- threshold_tuning: Current fitness (1.226) is constrained by a high turnover regularizer (0.085). By refining the signal to be more selective, we can improve net PnL and Martin ratio.

## Concrete changes from the parent
1. **Incorporated an overnight gap signal as a momentum-reversal trigger; specifically, (Open/Shift(Close, 1) - 1.0).** — Adding the overnight gap provides a non-intraday signal that reacts to overnight information, reducing the reliance on VWAP-deviation alone and improving style diversification.
2. **Reduced the EMA smoothing window from 60 to 40 bars to balance responsiveness and turnover.** — Shortening the window captures more recent microstructure shifts, which helps improve RankICIR by reducing the lag inherent in excessively long smoothing periods.
3. **Applied cross-sectional ZSCORE to signal components before multiplication.** — Standardizing components via ZSCORE ensures that different signals (abnormal volume vs. price pressure) are on comparable scales, preventing one signal from dominating the raw alpha through magnitude alone.

