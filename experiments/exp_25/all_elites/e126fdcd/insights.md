# Factor `e126fdcd` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ed282f42`; explore=`8a49ffde`; inspirations=`77a86814`, `90b6f0ab`

## Why this mutation
I am introducing a more sensitive price-volume interaction by replacing the static 60-day correlation with abnormal volume dynamics and a price-VWAP divergence ratio, addressing the rigid nature of the previous macro-tilt. This hybrid approach preserves the macro-regime conditioning of the previous successful iteration while adding microstructure depth to improve RankICIR and reduce turnover regularizer impact.

## Insights used
- The current correlation-based mechanism (TS_CORR) shows poor IC (0.0002) and negative fitness (-2.128). Abandon simple price-volume correlation for more predictive microstructure signals like VWAP-deviation or abnormal turnover.
- The current price-volume interaction is limited to CORR(ret, v). Introduce abnormal volume (volume / TS_MEAN(volume, 60)) or price-vwap divergence to increase the mechanism's predictive edge.
- Signal turnover is 34.5, significantly higher than the ideal <10x. Factor autocorrelation is 0.895. Increase the decay horizon in DECAYLINEAR or add a smoothing filter to reduce turnover.

## Concrete changes from the parent
1. **Incorporated abnormal volume as an intensity scalar for the price-volume interaction, using a 60-day rolling mean for normalization.** — Abnormal volume helps differentiate between organic price movement and liquidity-driven momentum, providing a more robust signal than raw volume correlation.
2. **Integrated price-to-VWAP divergence to capture intraday microstructure friction, scaled by the FX-regime trend.** — Price-VWAP divergence identifies mean-reversion or momentum traps that simple price-return metrics miss, improving the alpha's predictive edge over short horizons.
3. **Extended the DECAYLINEAR window from 60 to 90 days to dampen signal turnover.** — Increasing the decay window acts as a low-pass filter, reducing high-frequency rank shifts and minimizing turnover costs.

