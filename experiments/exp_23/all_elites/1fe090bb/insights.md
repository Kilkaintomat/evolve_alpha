# Factor `1fe090bb` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6303431d`; explore=`e7439d5d`; inspirations=`fcc75cf5`, `d995acf8`

## Why this mutation
This mutation introduces a path-quality filter using TS_MIN to stabilize returns, improves signal granularity with SIGNEDPOWER, and increases smoothing to reduce turnover costs. These changes directly address the identified poor recency performance and high turnover metrics from the parental lineage.

## Insights used
- [strategy_mutation][beneficial][high]: The signal uses a binary up/down count (residual_ret > 0). Replace this with a magnitude-based function like SIGNEDPOWER(residual_ret, 0.5) to better capture outlier information and improve RankIC.
- [turnover_optimization][beneficial][medium]: Current signal_turnover_ann is 59.2, incurring a 0.148 penalty. Increase the DECAYLINEAR window from 20 to 60 to stabilize rank autocorrelation and lower turnover costs.
- [strategy_mutation][beneficial][high]: The MARTINE_RECENCY is low (-1.638). Introduce a drawdown-based filter (e.g., using TS_MIN of the last 20 bars) to penalize stocks entering extreme price-reversal zones.

## Concrete changes from the parent
1. **Shifted from discrete binary signals to continuous magnitude-based signals using signed power transforms.** — Replacing binary up/down counts with SIGNEDPOWER(x, 0.5) retains the directionality while capturing the magnitude of idiosyncratic moves, which improves the information content of the signal for the ranking.
2. **Increased signal persistence windows to reduce turnover.** — Widening the DECAYLINEAR window from 20 to 60 bars stabilizes the rank autocorrelation, directly reducing annual gross turnover and the associated penalty on the overall fitness metric.
3. **Added a path-quality penalty filter based on localized drawdowns.** — Using TS_MIN over a 20-bar window as a multiplier penalizes stocks in extreme reversal zones, improving the Martin recency ratio by filtering out high-volatility, low-quality price action.

