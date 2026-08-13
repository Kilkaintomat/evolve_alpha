# Factor `2793ee9f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`286ad8c7`; explore=`9b6f20b7`; inspirations=`1fe090bb`, `5e216568`

## Why this mutation
I am introducing a liquidity-beta adjustment (Amihud-based) to address the style crowding identified in the lineage, while simultaneously refining the Parkinson volatility scaling to be more robust. This preserves the successful idiosyncratic return extraction mechanism while shifting the signal source toward less crowded microstructure-based alpha.

## Insights used
- strategy_mutation [beneficial] [high]: Introduce a liquidity-beta mechanism (e.g., correlation between security return and market-wide Amihud shocks).
- microstructure_mechanism [beneficial] [medium]: The Parkinson range volatility (high/low) is used as a denominator. The current implementation lacks robustness to outliers; consider replacing with a rank-based vol-scaling or applying a logarithmic transformation to the volatility proxy.
- style_diversification [harmful] [high]: Style_max_corr=0.917 indicates this factor is a near-clone of existing momentum/volatility factors.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity sensitivity factor to capture idiosyncratic liquidity risk.** — MOEX returns are heavily influenced by liquidity shocks. By measuring the sensitivity of individual returns to market-wide turnover fluctuations, we capture a risk premium that is orthogonal to standard momentum, directly addressing the style crowding observed in the parent.
2. **Replaced raw Parkinson volatility scaling with a log-normalized, rank-based volatility adjustment.** — Outliers in the High/Low ratio often skew the denominator. Log-normalization and cross-sectional ranking of volatility stabilize the scaling factor, ensuring the alpha signal is not drowned out by extreme intraday volatility spikes.

