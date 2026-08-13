# Factor `b64be66d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db959d79`; explore=`2046a81c`; inspirations=`41c23d0e`, `56d17753`

## Why this mutation
I introduced a non-linear overnight gap feature to capture informational drift distinct from intraday momentum, while increasing the smoothing window to 252 days to stabilize the rank autocorrelation and reduce turnover costs. These changes directly address the high signal turnover and poor Martin recency noted in recent metrics, moving toward a more persistent, structural alpha signal.

## Insights used
- [strategy_mutation][beneficial][medium]: The signal ignores overnight gaps. Incorporating the close/open overnight return vs open/close intraday return as a separate component could provide a non-correlated anomaly.
- [matrix_reinitialization][beneficial][high]: The smoothed_signal uses EMA(120), which contributes to high turnover (70.4). Increase the EMA decay constant to 252 days to improve rank autocorrelation and lower turnover costs.
- [policy_bias_optimization][fragile][high]: The martin_recency score (-3.85) suggests inconsistent performance. Introduce a TS_RANK or ZSCORE normalization on the factor components before blending to ensure cross-sectional stability.

## Concrete changes from the parent
1. **Integration of an intraday-overnight return differential feature.** — Separating overnight gaps from intraday momentum helps capture distinct market regimes; this provides a diversification source that is often under-exploited in pure intraday momentum strategies.
2. **Increased signal smoothing (EMA from 120 to 252 days) with pre-blend ZSCORE normalization.** — Smoothing over a longer horizon aligns the signal with structural persistence (targeting 0.9 autocorrelation), while pre-blend normalization ensures that disparate signal magnitudes do not distort the final composite.

