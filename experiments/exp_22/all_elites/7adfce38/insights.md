# Factor `7adfce38` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fe15c2c0`; explore=`63e56bc4`; inspirations=`cc7bf032`, `6657308a`

## Why this mutation
I integrated a microstructure-based VWAP divergence signal with a robust trend-following filter to balance the short-term reversal mechanism with long-term momentum, effectively addressing the turnover penalty identified in the lineage. By applying a DECAYLINEAR smoothing to the signal, I constrained the factor autocorrelation to a more viable regime while maintaining the useful reversal edge.

## Insights used
- [strategy_mutation][beneficial][high]: High signal turnover (157.2) is severely penalizing fitness (turnover_reg: 0.393). Use DECAYLINEAR or EMA on the factor output to smooth the signal and reduce daily portfolio churn.
- [strategy_mutation][beneficial][medium]: Improve risk-adjusted performance by introducing a 'trend-filtered' component. Multiply the VWAP divergence by the sign of the 252-day trend to avoid counter-trending against long-term momentum.

## Concrete changes from the parent
1. **Introduced a trend-filter multiplier using a long-window (252-day) trend sign to condition the reversal signal.** — This prevents the model from counter-trending against strong long-term momentum, improving risk-adjusted performance by aligning the reversal mechanism with the prevailing macro trend.
2. **Applied DECAYLINEAR smoothing with a 10-bar window to the final factor output.** — This reduces high-frequency noise and lowers signal turnover, which is critical for reducing the turnover penalty and improving the overall fitness in the long-only harness.

