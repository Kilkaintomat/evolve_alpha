# Factor `a5a2b879` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8fefb0b8`; explore=`26662550`; inspirations=`d6dca84c`, `fa22de3e`

## Why this mutation
I synthesized the robust reversal logic of Parent 2 with modern liquidity-conviction adjustments to address style crowding and high turnover. By incorporating abnormal volume and smoothing via DECAYLINEAR, the factor shifts from a noisy 6-day correlation to a disciplined 20-day liquidity-momentum interplay.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce volume-based anomalies: multiply the current trend by the ratio of current volume to 60-day median volume (abnormal volume) to modulate price signals by strength of conviction.
- [strategy_mutation][beneficial][high]: The current factor mimics a short-term price-volume correlation anomaly. High signal turnover (128.2) reduces fitness significantly. Mutation should introduce a smoothing mechanism or longer window to lower turnover while preserving the RankIC.
- [turnover_regularization][beneficial][medium]: Factor autocorrelation (0.774) is moderate but turnover is high. Using DECAYLINEAR on the final ranking output could stabilize the signal and reduce the regularizer penalty without sacrificing predictive power.

## Concrete changes from the parent
1. **Integrated abnormal volume (current volume vs 60-day moving average) as a conviction scaler to weight the intraday reversal signal.** — This acts as a 'conviction filter'. Price moves accompanied by higher-than-average volume are often more persistent; using this to modulate the reversal signal improves the RankIC by isolating liquidity-driven price noise from fundamental shifts.
2. **Extended the correlation window to 20 days and applied a 20-day DECAYLINEAR smoothing.** — Extending the window reduces signal noise and dampens sensitivity to transient microstructure spikes. DECAYLINEAR provides a stable, persistent weighting that keeps the signal turnover within a range that balances RankIC retention and penalty minimization.

