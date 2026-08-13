# Factor `5b9de538` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9024d363`; explore=`8033ffb5`; inspirations=`868c33a9`, `79e71138`

## Why this mutation
I am introducing a robust volume-price correlation signal to augment the microstructure mechanism, addressing the high signal turnover while leveraging the beneficial insights regarding volume-based liquidity shocks. By incorporating a logarithmic transformation on volume ratios and scaling with Parkinson-volatility to handle outliers, I aim to improve signal persistence and stability, which are critical for the Martin ratio.

## Insights used
- [strategy_mutation][beneficial][high]
- [signal_mechanics][fragile][medium]
- [microstructure_expansion][beneficial][high]

## Concrete changes from the parent
1. **Implemented logarithmic volume ratio normalization to mitigate outlier sensitivity; specifically using LOG(TV / TS_MEAN(TV, 20)).** — Log transformation compresses the impact of extreme volume spikes, preventing small-cap liquidity traps from bloating the signal and increasing the robustness of the abnormal volume mechanism.
2. **Integrated an intraday range-based volatility stabilizer for the VWAP pressure signal.** — Normalizing by the Parkinson range focuses the signal on idiosyncratic price movement rather than noise, which historical lineage shows improves the Martin ratio and Sharpe.
3. **Reduced the DECAYLINEAR smoothing window to 40 bars for improved reactivity to microstructure shifts.** — Aligning the decay window with a shorter horizon reduces lagging signals while maintaining enough persistence to keep annual turnover below the penalty threshold, addressing the rigid factor_autocorr_raw.

