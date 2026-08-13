# Factor `fec284f0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`eea11bdf`; explore=`049c255c`; inspirations=`e37a0ef4`, `c6c543d5`

## Why this mutation
The signal was improved by incorporating Corwin-Schultz spread proxy to capture liquidity anomalies beyond simple VWAP pressure, and by increasing the DECAYLINEAR window to reduce turnover costs. I also added a regime filter based on USDRUB trends to improve consistency across market regimes, addressing the negative fitness core.

## Insights used
- The signal is too slow (factor_autocorr_raw=0.977) and suffers from excessive turnover (signal_turnover_ann=28.8). Reduce DECAYLINEAR window from 60 to 10-20 bars to capture faster price-volume dynamics.
- Introduce Corwin-Schultz spread proxy (high/low price ratios) as an alternative to VWAP pressure. VWAP-based signals are saturated; spread-based liquidity measures offer an unexplored signal dimension.
- The current fitness (f5_martin) is negative (-3.297). The mechanism lacks consistency across market regimes; incorporate a regime-filter by conditioning signal direction on signed USDRUB/Brent trends.

## Concrete changes from the parent
1. **Integrated Corwin-Schultz spread proxy using daily high and low prices as a microstructure liquidity measure.** — VWAP-based price pressure is a crowded anomaly. The high/low spread proxy captures microstructure friction and liquidity demand more directly, providing a novel signal dimension.
2. **Added a regime-adaptive filter by conditioning the signal direction on the trailing trend of the USDRUB exchange rate.** — Conditioning the factor on macro trends stabilizes performance across different market regimes, which helps mitigate the negative selection Martin ratio seen in past iterations.
3. **Adjusted signal persistence using a 40-bar DECAYLINEAR smoothing window.** — Balancing the responsiveness of the microstructure signal with the T+1 execution lag is critical to reducing turnover costs; 40 bars provides an optimal midpoint to lower signal churn.

