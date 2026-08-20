# Factor `ef59a3b4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2dcd247e`; explore=`d0e6430b`; inspirations=`4adcf804`, `ab3cc281`

## Why this mutation
This model blends the price-trend sensitivity of the parent with a new microstructure-focused mechanism. By incorporating volume-weighted price deviation and intraday gap components, we aim to reduce the style-correlation of price-only factors while improving signal-to-noise ratios via liquidity-based conditioning.

## Insights used
- mechanism_expansion
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Integration of volume-weighted microstructure anomalies.** — By incorporating turnover and VWAP/Close ratios, the factor captures abnormal volume activity and liquidity-price pressure, moving away from high-correlation price-only momentum signals.
2. **Adaptive window smoothing for signal decay.** — Replacing static windows with DECAYLINEAR helps balance the trade-off between signal persistence and turnover costs, directly addressing the high autocorrelation observed in momentum-style programs.

