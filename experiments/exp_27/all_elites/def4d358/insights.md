# Factor `def4d358` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d5ba88f5`; explore=`a7215e23`; inspirations=`6e4b446a`, `edc3ca2d`

## Why this mutation
I am replacing the overly rigid Parkinson-volatility interaction with a multi-component microstructure signal that splits price pressure into intraday and overnight buckets and incorporates a liquidity filter. This addresses the high signal-turnover issues seen in the lineage while capturing more granular alpha signals.

## Insights used
- The 'price_pressure' (close/vwap - 1) is a strong intraday signal. Split this into overnight (open/yesterday close) and intraday (close/open) components to capture distinct microstructure effects.
- Introduce an interaction with liquidity, such as dividing the signal by ADV, to filter out noise in illiquid names.
- Excessive rank autocorrelation (0.995) leads to high signal turnover and sub-optimal fitness. Introduce a non-linear threshold or decay function (e.g., DECAYLINEAR) to improve responsiveness and reduce turnover costs.

## Concrete changes from the parent
1. **Decomposed price pressure into intraday (close/open) and overnight (open/prev_close) components.** — Microstructure effects often manifest differently during session open vs. close; separating these components allows the ranking to isolate specific overnight gap mean-reversion and intraday momentum.
2. **Normalized signal components by daily volume (ADV proxy) and smoothed with a longer 40-bar EMA.** — Dividing by volume filters out noise from illiquid assets, while the longer EMA window reduces signal turnover (autocorrelation), helping the factor survive the T+1 execution lag.

