# Factor `cd49cddc` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`dfd77f5a`; explore=`fbb4a146`; inspirations=`b46e361e`, `c3628a96`

## Why this mutation
I am addressing the high turnover and low consistency identified in the lineage by replacing the aggressive Parkinson-based volatility gate with a dampened version and introducing an Amihud-based liquidity anomaly to capture structural risk premia. The strategy balances the successful momentum mechanism with a new microstructure-liquidity component to improve Martin_recency and reduce signal churn.

## Insights used
- Turnover is too high (141.8) for the signal quality, hurting fitness via turnover_reg (0.354). Increase the window of DECAYLINEAR for trend or apply EMA smoothing to the final raw_signal to improve autocorrelation.
- Current signals are heavily focused on trend/macro. Introduce a volume-based liquidity anomaly like the Amihud illiquidity measure (abs(ret)/value) to capture risk-premium shifts not present in the current trend-heavy model.
- Martin_recency (-1.692) indicates poor consistency across blocks. The current mechanism overfits recent regimes. Introduce a sanity-check gate using long-term (252-day) historical mean reversion to anchor the trend signal.

## Concrete changes from the parent
1. **Replaced multiplicative volatility gating with an additive penalty using the Amihud illiquidity measure (abs(ret)/value).** — Multiplicative gating was too aggressive and compressed signals; additive penalties allow for more granular control over signal quality without sacrificing coverage.
2. **Introduced a 252-day rolling mean-reversion sanity check to anchor the long-term trend signal.** — This serves as a structural anchor to prevent the momentum signal from over-extending during trending regimes, improving consistency (Martin_recency).
3. **Applied an EMA smoothing to the final raw_signal calculation.** — Smoothing the final signal reduces high-frequency churn, directly addressing the high annual turnover (141.8) identified in the lineage.

