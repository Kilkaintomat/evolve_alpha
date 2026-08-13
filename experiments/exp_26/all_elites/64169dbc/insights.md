# Factor `64169dbc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3c92e39f`; explore=`73ecfa1e`; inspirations=`fc20d929`, `3fedaf29`

## Why this mutation
I am combining the microstructure-sensitive overnight/intraday return decomposition with a robust non-linear trend-strength filter to address the noise in the previous signal. By replacing the rigid FX regime gate with a path-quality measure based on RSQUARE_T, I expect to improve signal consistency in regime-less periods while maintaining liquidity-driven alpha capture.

## Insights used
- [strategy_mutation][beneficial][high]: The factor utilizes a cross-product of overnight/intraday returns and volume conviction. The low RankIC (0.0005) suggests the current interaction is noisy. Shift towards non-linear volume interactions.
- [strategy_mutation][beneficial][high]: The current alpha lacks path-quality features. Introduce a trend-strength component (e.g., RSQUARE_T of price against time) to filter out regime-less periods that dilute IC.
- [threshold_tuning][rigid][medium]: Factor autocorrelation (0.911) is high, nearing the slow-churn limit. The DECAYLINEAR(20) smoothing keeps it stable but limits responsiveness. Reduce window to 10 to increase alpha capture frequency.

## Concrete changes from the parent
1. **Integrated an RSQUARE_T trend-strength filter to penalize regime-less, noisy price movement.** — Adding a trend-strength component filters out periods where the price action lacks directionality, which dilutes the Information Coefficient. This mechanism is generalizable to most alpha-factor pipelines as a quality-control gate.
2. **Reduced smoothing window to 10 bars and adjusted volume interaction to be non-linear.** — Decreasing the window improves signal responsiveness to short-term microstructure inefficiencies, while non-linear volume processing helps prevent extreme volume spikes from dominating the ranking.

