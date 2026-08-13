# Factor `3dd5907b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e7482ed0`; explore=`35e3a11e`; inspirations=`d5fe04cf`, `05980d5a`

## Why this mutation
The current composite signal suffers from excessive turnover and sensitivity to noise in the individual components like Amihud shocks. By replacing the noisy additive components with conditional gating and replacing the static RSQUARE trend filter with a volatility-normalized trend measure, we improve signal robustness and reduce churn, targeting the high signal_turnover_ann.

## Insights used
- [strategy_mutation][beneficial][high]
- [parameter_tuning][rigid][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Replaced additive noisy components with conditional gating logic.** — Using Amihud liquidity as a conditional filter instead of an additive signal reduces the influence of noisy microstructure data, which has been shown to improve signal stability and reduce unnecessary turnover.
2. **Replaced static RSQUARE trend filter with a volatility-normalized trend measure.** — Static trend filters often suppress good signals during low-volatility regimes. Volatility-normalization ensures the trend measure adapts to the market's current noise floor, enhancing the Martin ratio.
3. **Aligning beta-residualization window to 250 days.** — Matching the simulator's beta estimation window reduces lead-lag noise in the residual calculation, creating a more accurate idiosyncratic skill signal.

