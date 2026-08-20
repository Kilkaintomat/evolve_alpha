# Factor `02a34234` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c15cc58a`; explore=`0546b62d`; inspirations=`b35d0c0c`, `e44ff79b`

## Why this mutation
The current factor suffers from high turnover and redundant churn by additively blending two signals. I am replacing the additive logic with a multiplicative combination gated by abnormal volume to reduce noise, and introducing a momentum-based macro-tilt correlated to USDRUB to diversify the alpha source and improve signal-to-noise ratio.

## Insights used
- Factor displays high autocorrelation (0.924) and high turnover (69.8), suggesting redundant churn. Current mechanism blends two signals (gap, vwap) additively; shift to multiplicative or conditional logic to improve ICIR.
- The current mechanism is style-correlated (style_max_corr 0.694). Integrate a liquidity-beta component (e.g., correlation of stock returns to market-wide Amihud shocks) to move into an underexplored mechanism space.
- Current price-volume signal (VWAP divergence) is basic. Introduce an abnormal volume component (e.g., volume/TS_MEAN(volume, 60)) to filter divergence, improving the signal-to-noise ratio.

## Concrete changes from the parent
1. **Transition from additive rank combination to a multiplicative signal integration gated by abnormal volume.** — Additive rank combinations often mask idiosyncratic noise; multiplicative structures are more sensitive to convergence of signals, and abnormality filtering reduces false signals from low-volume regimes.
2. **Integration of a secondary macro-tilt using USDRUB correlation to reduce style correlation.** — Integrating macro-sensitive signals helps de-correlate the factor from pure momentum or liquidity style anchors, potentially improving risk-adjusted returns (Sharpe) and reducing style-max-corr.

