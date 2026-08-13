# Factor `5eec61a9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`54000799`; explore=`828973d3`; inspirations=`2b694a72`, `9525464b`

## Why this mutation
I am introducing a more robust Parkinson-volatility range proxy to replace the noise-prone (H-L)/V measure, while simultaneously parameterizing the macro filter to incorporate multiple look-back regimes. These changes address the liquidity-beta sensitivity and turnover constraints identified in the lineage, leveraging the Parent's microstructure foundation while improving signal persistence.

## Insights used
- [strategy_mutation][fragile][high]
- [strategy_mutation][beneficial][medium]
- [policy_bias][rigid][medium]

## Concrete changes from the parent
1. **Replaced noisy h-l/v price discovery proxy with a Parkinson volatility estimator (ln(H/L)^2) for more robust intraday noise capture.** — The original (H-L)/V was sensitive to volume spikes, introducing noise. Parkinson range is a standard, robust estimator of price discovery; moving to it provides a more stable foundation for the microstructure signal.
2. **Parameterized the USDRUB macro trend filter by combining 20, 60, and 120-day look-backs instead of a single 40-day window.** — A single window is rigid; averaging multiple regimes captures macro volatility across different timescales, improving the robustness of the regime-filter and reducing reliance on a single temporal parameter.
3. **Extended signal smoothing using DECAYLINEAR(200) on top of the EMA(300) to further curb turnover.** — Lineage shows turnover remains slightly above the target. Combining EMA and DECAYLINEAR provides a layered smoothing approach that enforces higher rank-autocorrelation.

