# Factor `d503263b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`37200a39`; explore=`c85c69a8`; inspirations=`619733cd`, `19db83bc`

## Why this mutation
The current factor has high recency-weighted RankICIR but suffers from high autocorrelation and poor Martin recency. I am introducing a Parkinson-range volatility normalization to replace the standard deviation measure, which better captures intraday microstructure dynamics, and incorporating a turnover-weighted residual return component to improve signal persistence and reduce the regularizer penalty.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_expansion

## Concrete changes from the parent
1. **Replaced standard deviation normalization with Parkinson-range volatility (high/low).** — Standard deviation measures price dispersion on close-to-close, while Parkinson range utilizes intraday high and low values to capture price volatility more accurately. This provides a more robust scaling factor for alpha components, helping stabilize performance across diverse market regimes.
2. **Integrated an abnormal-volume-weighted residual return.** — By scaling residual returns with volume relative to its 60-day mean, the factor prioritizes information-rich price movements. This improves signal conviction and helps the model differentiate between forced liquidations and genuine alpha-driven returns.

