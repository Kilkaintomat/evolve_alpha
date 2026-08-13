# Factor `0b9820c1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a131d2f8`; explore=`6c795dbf`; inspirations=`217c065a`, `0381dada`

## Why this mutation
The current mechanism suffers from high turnover and style overlap. I am introducing an Amihud liquidity anomaly and a volume-price trend divergence to broaden the alpha source while using longer-term EMA smoothers to stabilize the signal and reduce the turnover regularizer penalty.

## Insights used
- strategy_mutation
- turnover_optimization
- mechanism_expansion

## Concrete changes from the parent
1. **Integration of a 120-day Amihud illiquidity measure to capture structural liquidity premiums.** — Adding Amihud illiquidity helps differentiate the signal from pure momentum, addressing the style_max_corr concern and capturing a known, persistent alpha source.
2. **Smoothing signals with 60-day EMA and introducing a conviction-weighted trend component.** — Extending windows to 60-day EMAs reduces signal churn (autocorrelation), lowering the impact of the turnover regularizer which currently degrades fitness.

