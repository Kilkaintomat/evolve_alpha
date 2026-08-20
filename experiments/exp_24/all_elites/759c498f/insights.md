# Factor `759c498f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`62849368`; explore=`199b06df`; inspirations=`2313b27b`, `d74daba3`

## Why this mutation
This mutation transitions from a simple price-based RSI momentum factor to a macro-conditioned volume-price interplay mechanism. By integrating USDRUB volatility and volume-adjusted price momentum, we reduce the clone effect of the RSI-style oscillator while improving sensitivity to regime-based liquidity pressures.

## Insights used
- [strategy_mutation][harmful][high]: Current mechanism is a clone-prone RSI-style momentum variant (style_max_corr=0.938). Introduce volume-price interplay to differentiate from price-only momentum.
- [strategy_mutation][fragile][high]: Martin_recency is low (-2.362), suggesting inconsistent performance across time regimes. Incorporate a macro-conditioned tilt, like USDRUB or Brent trend, to adapt to regime shifts.
- [strategy_mutation][beneficial][high]: The factor relies solely on close price returns. Introduce turnover/volume ratio (turnover) as a conditioning filter to identify stocks with abnormal volume pressure instead of pure momentum.

## Concrete changes from the parent
1. **Integrated a macro-conditioned volatility multiplier using USDRUB data to adjust factor intensity.** — Adding macro-context helps the factor scale exposure based on systemic risk regimes, addressing the poor Martin ratio observed in the parent.
2. **Replaced simple price momentum with a volume-pressure conditioned relative strength indicator.** — Integrating turnover allows the factor to distinguish between momentum driven by sustainable investor interest versus ephemeral price noise, reducing style crowding.

