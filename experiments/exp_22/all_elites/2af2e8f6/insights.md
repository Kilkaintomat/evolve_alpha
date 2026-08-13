# Factor `2af2e8f6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`50543880`; explore=`924066da`; inspirations=`15279d1a`, `cb4dd125`

## Why this mutation
The current mechanism suffers from extreme turnover (285.3) due to high-frequency VWAP sensitivity. I am introducing a structural liquidity filter (Amihud) to mask out noisy periods and replacing the brittle 10-day EMA with a 20-day DECAYLINEAR to lower rank churn while retaining idiosyncratic alpha captured by beta-residualization.

## Insights used
- [strategy_mutation][harmful][high]: Factor signal turnover (285.3) is extremely high, driving a 0.713 penalty.
- [parameter_tuning][rigid][medium]: The 10-day EMA on residual returns is overfitting to short-term noise.
- [strategy_mutation][beneficial][high]: The signal lacks a structural liquidity component. Incorporate the Amihud illiquidity factor (abs(ret)/value) to filter out names.

## Concrete changes from the parent
1. **Integrated an Amihud-based liquidity filter (abs(ret)/value) as a cross-sectional denominator to dampen signal strength in noisy, low-liquidity regimes.** — This addresses the high turnover and noise-sensitivity by effectively penalizing names where price changes occur without commensurate value turnover, focusing the alpha on names with institutional credibility.
2. **Replaced the 10-day EMA with a 20-day DECAYLINEAR on the residualized return component.** — DECAYLINEAR provides a more robust, persistent temporal signal compared to the reactive EMA, which helps stabilize ranks and reduce signal turnover regularizer costs.

