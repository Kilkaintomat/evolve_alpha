# Factor `9183ca09` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`011484b2`; explore=`f03adbcc`; inspirations=`2f52a0ce`, `82ac6847`

## Why this mutation
I am introducing an overnight gap component to decompose the microstructure pressure and replacing the aggressive EMA(60) with a more responsive EMA(30) to capture sharper alpha. By incorporating a signed volume-return correlation, I differentiate directional conviction from pure noise to improve signal quality.

## Insights used
- The signal uses (Close-VWAP)/Close, which captures intraday mean-reversion. Incorporate overnight gaps (Close_t-1 to Open_t) to add a distinct mechanism outside pure intraday liquidity pressure.
- The EMA(60) smoothing is aggressive, potentially lagging behind microstructure changes. Reduce smoothing to improve RankIC/RankICIR.
- Introduce a signed term, such as the correlation between returns and volume, to differentiate between bullish vs bearish liquidity-driven pressure.

## Concrete changes from the parent
1. **Decomposed price pressure into intraday (Close-VWAP) and overnight (Open-Close[t-1]) components.** — Overnight gaps provide a distinct behavioral signal from intraday trading pressure, helping to reduce reliance on a single mechanism and lowering style correlation.
2. **Reduced EMA smoothing window from 60 to 30 bars and introduced a volume-weighted return correlation term.** — Faster smoothing improves information decay alignment, while signed volume-return correlation captures directional conviction, increasing the alpha's sensitivity to momentum-liquidity interactions.

