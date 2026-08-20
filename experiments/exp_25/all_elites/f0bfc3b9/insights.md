# Factor `f0bfc3b9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`86cfbbc4`; explore=`ff08e68d`; inspirations=`573354cd`, `e34509ca`

## Why this mutation
I am optimizing the microstructure signal by replacing the rigid 12-day smoothing with a more robust 60-day window to reduce turnover penalties and improving the conviction gate by substituting turnover-based ranks for abnormal volume relative to the mean. This aligns the signal with higher-conviction institutional footprints while preserving the core microstructure logic of VWAP-to-close deviation.

## Insights used
- [strategy_mutation][beneficial][high]: The current turnover is too high (81.2), causing a large regularizer penalty (0.203). Increase the DECAYLINEAR window from 12 to 60+ to stabilize the signal and reduce turnover.
- [strategy_mutation][beneficial][high]: The RankICIR (0.012) is very low. Introduce a regime-switching bias by multiplying the signal by the sign of the 20-day moving average of IMOEX returns to align with the market trend.
- [strategy_mutation][beneficial][medium]: The liquidity gate uses TS_RANK(tv, 20). Replace this with a ZSCORE of abnormal volume (current volume vs 20-day mean) to better isolate liquidity shocks from baseline volume.

## Concrete changes from the parent
1. **Increased the DECAYLINEAR window from 12 to 60 days.** — High turnover metrics (81.2) were triggering punitive regularizers. Expanding the decay window smooths the signal, reducing churn and improving the net fitness by decreasing the turnover regularizer.
2. **Replaced TS_RANK(turnover) with ZSCORE(volume / TS_MEAN(volume, 20)).** — Z-scoring abnormal volume captures the magnitude of liquidity shocks rather than just the relative rank, allowing for better identification of high-conviction institutional entry/exit events.
3. **Applied a sign-multiplier based on the 20-day moving average of IMOEX returns.** — Aligning the signal with the prevailing market trend acts as a regime-switching bias, which helps improve the RankICIR by filtering against counter-trend microstructure noise.

