# Factor `3826fa10` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c03d8f02`; explore=`a01281c7`; inspirations=`704d4035`, `d15f5b7f`

## Why this mutation
The factor incorporates an explicit beta-neutralization step to reduce systematic market exposure and leverages Parkinson's volatility for more robust risk-scaling. By applying non-linear regime interactions and shortening the decay window, we enhance responsiveness and capture alpha signals that are more distinct from crowded momentum anchors.

## Insights used
- strategy_mutation [beneficial] [high]: The factor currently lacks beta-neutralization before ranking. Explicitly perform REGBETA-based residualization to ensure the alpha is not just capturing market beta exposure.
- volatility_scaling [beneficial] [medium]: Dampened_factor uses TS_STD(ret, 20). Replace standard deviation with Parkinson range (high/low) to capture intraday volatility spikes, likely improving the information horizon.
- parameter_tuning [rigid] [medium]: DECAYLINEAR(10) is too slow given the low rank_ic. Shorten the decay window to 5 bars to improve responsiveness to short-term alpha signals.

## Concrete changes from the parent
1. **Implemented beta-neutralization by residualizing returns against market returns using REGBETA.** — Residualizing against market beta ensures that the ranking isolates idiosyncratic stock performance, which improves the precision of alpha identification and reduces systematic market risk.
2. **Replaced TS_STD with Parkinson-range volatility for risk-dampening.** — Parkinson-range volatility captures intraday high-low ranges more effectively than simple close-to-close standard deviation, reducing the noise in volatility-adjusted momentum.
3. **Shortened the final decay horizon from 10 bars to 5 bars.** — A shorter decay window increases the signal's responsiveness to fast-moving microstructure information, helping to correct the low RankIC observed in recent generations.

