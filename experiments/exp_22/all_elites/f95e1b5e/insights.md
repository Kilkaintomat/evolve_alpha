# Factor `f95e1b5e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`33ee60d3`; explore=`fb0db57f`; inspirations=`92c58a5c`, `412d13d1`

## Why this mutation
I am addressing high turnover by replacing the static Amihud ranking with a normalized 'abnormal' liquidity shock and introducing a volume concentration mechanism to capture institutional flow intensity. These changes improve signal stability while diversifying the alpha components, replacing the rigid static weighting with a more adaptive, volatility-dampened structure.

## Insights used
- [strategy_mutation][beneficial][high]
- [feature_engineering][beneficial][high]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Replaced static Amihud ranking with a dynamically normalized 'abnormal' liquidity shock relative to a 252-day rolling mean.** — Normalizing the liquidity signal against its own history captures idiosyncratic shocks rather than static levels, which reduces noise in factors that rely on institutional microstructure.
2. **Integrated a 'Volume Concentration' signal (value / TS_MEAN(value, 20)) to identify institutional intensity.** — Volume concentration provides a clear proxy for institutional activity independent of price, adding a novel dimension to the alpha that helps distinguish genuine flow from noise.
3. **Increased DECAYLINEAR windows from 252 to 500.** — Extending the decay horizon forces the alpha to look for persistent structural trends rather than daily noise, directly reducing signal churn and lowering turnover regularizer penalties.

