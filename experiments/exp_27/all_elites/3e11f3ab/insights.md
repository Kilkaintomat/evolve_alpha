# Factor `3e11f3ab` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0871ee5e`; explore=`01d282c5`; inspirations=`e466e03f`, `16cc6f46`

## Why this mutation
The current factor suffers from extreme inertia and poor predictability (RankIC near zero). I am replacing the additive composite with an interaction of overnight gap and volatility-adjusted intraday price drift, using Parkinson Range Volatility as a volatility gate to avoid high-noise periods.

## Insights used
- strategy_mutation[harmful][high]: The signal has extreme persistence (factor_autocorr_raw=0.987) causing high turnover costs (signal_turnover_ann=30.5). Mutation should introduce a faster decay or mean-reversion component to reduce rank autocorrelation.
- mechanism_shift[harmful][high]: The RankIC is near zero (-0.0009), indicating the core mechanism (FLOW + AMIHUD + GAP) is not predictive. Replace the current additive composite with an interaction-based mechanism like volatility-adjusted overnight gap.
- strategy_mutation[fragile][medium]: The factor relies on raw return-volume correlation which is heavily mined; shift towards path-quality metrics like Parkinson range volatility or high-low spread-based Amihud to better capture microstructure frictions.

## Concrete changes from the parent
1. **Replaced the additive composite of flow/liquidity indicators with an interaction-based signal: Overnight Gap modulated by Inverse Parkinson Range Volatility.** — Previous additive models were too generic and noisy; interacting the gap signal with a volatility-quality metric targets the microstructure regime directly, which is more robust to regime shifts.
2. **Removed DECAYLINEAR smoothing in favor of raw signal construction.** — High persistence (autocorr ~0.99) and the 1.0 IC decay horizon indicate the alpha is purely short-term; removing the smoothing allows the factor to catch ephemeral microstructure alpha before it decays.

