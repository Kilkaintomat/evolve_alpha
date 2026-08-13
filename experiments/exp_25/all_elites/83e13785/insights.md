# Factor `83e13785` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fcb9c4cf`; explore=`baf48999`; inspirations=`8253c0c7`, `ec3b8894`

## Why this mutation
This factor combines macro-conditioned price-volume interaction with liquidity-based microstructure frictions to move beyond simple momentum/reversal clones. By using long-window (60-day) smoothing and normalizing price-VWAP deviations against macro trends, we aim to reduce turnover and increase signal persistence.

## Insights used
- [strategy_mutation][beneficial][high]: Factor signal_turnover_ann is 83.3, causing a turnover_reg of 0.208, which significantly hurts the fitness score. Implement smoothing (e.g., EMA) on the output factor to decrease signal turnover.
- [strategy_mutation][fragile][medium]: The 10-bar window for TS_CORR is too short and noisy. Increase the look-back window to 60 or 120 bars to capture more stable, regime-dependent relationships instead of short-term noise.
- [mechanism_expansion][fragile][medium]: The factor relies solely on close price returns. Incorporate 'turnover' or 'vwap' to capture microstructure frictions, as current style_max_corr (0.868) suggests it is a momentum/reversal clone.

## Concrete changes from the parent
1. **Implemented a 60-bar EWMA-smoothed price-VWAP deviation factor modulated by macro-trend interaction.** — Replacing short-term price-volume correlations with price-VWAP deviations (liquidity pressure) significantly reduces noise. EWMA smoothing at 60 bars stabilizes the signal, reducing turnover costs and improving the signal-to-noise ratio in line with the identified fragmentation of standard momentum/reversal styles.

