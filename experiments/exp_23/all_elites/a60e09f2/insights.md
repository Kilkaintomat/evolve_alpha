# Factor `a60e09f2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d14d5288`; explore=`042126ef`; inspirations=`fcc75cf5`, `a418a543`

## Why this mutation
I am introducing an abnormal volume shock mechanism to detect liquidity-driven price movements and a volatility-adjusted momentum term to fix the poor Martin Recency score. These changes combine structural persistence with better tail-risk management to improve the beta-residual performance.

## Insights used
- feature_engineering[beneficial][high]: The volume norm (vol/TS_MEAN(vol, 60)) is a static ratio. Introduce an 'abnormal volume' component using a volatility-adjusted volume shock or price-volume correlation to detect genuine information flow.
- strategy_mutation[harmful][high]: The negative b2_sharpe (-0.398) indicates poor beta-residual performance. The factor is likely capturing market beta rather than unique alpha. Subtract REGBETA(ret, mkt_ret, 252) * mkt_ret to neutralize market exposure.

## Concrete changes from the parent
1. **Integrated an abnormal volume signal and re-introduced beta-neutralization to improve alpha purity.** — Adding an abnormal volume component helps isolate information-heavy volume days from noise, while re-introducing beta-neutralization directly addresses the observed negative b2_sharpe and market beta leakage.

