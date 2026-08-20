# Factor `cc92a648` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a76e32d1`; explore=`0a9d938d`; inspirations=`3549d991`, `4acd96ac`

## Why this mutation
This model combines momentum-based price trends with volume-based liquidity shocks, moving away from pure volatility proxies to improve style independence and RankICIR. By incorporating volume-weighting and EMA smoothing, we reduce signal turnover and address the fragility of the raw volatility factor.

## Insights used
- [strategy_mutation][harmful][high]: The current volatility-based mechanism (TS_STD/close) correlates too strongly with existing volatility factors (style_max_corr 0.866). Shift to price-volume interplay or liquidity shocks to achieve better style independence.
- [strategy_mutation][beneficial][medium]: Given the poor RankICIR (-0.051), consider incorporating Amihud illiquidity or volume-to-value ratios rather than just price volatility to exploit liquidity-risk premiums that are less saturated in the archive.
- [parameter_tuning][fragile][medium]: The factor returns are dominated by high-frequency noise. Introduce an EMA or DECAYLINEAR smoothing wrapper to stabilize the cross-sectional ranking and lower the signal_turnover_ann.

## Concrete changes from the parent
1. **Integrated a volume-conditioned momentum mechanism using price trends weighted by relative turnover.** — Moving from pure price volatility (which correlated with style anchors) to a volume-weighted momentum signal helps capture institutional flow and improves style independence, addressing the high style_max_corr seen in the volatility-based parent.
2. **Implemented EMA smoothing on the final ranking signal to reduce turnover.** — The parent factor exhibited extremely high autocorrelation. Smoothing the signal with an EMA reduces high-frequency churn and lowers the turnover penalty, which directly improves the net fitness.

