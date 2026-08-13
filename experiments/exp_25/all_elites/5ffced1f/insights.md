# Factor `5ffced1f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4fa38f87`; explore=`67fb8e92`; inspirations=`1103373a`, `ac5efc83`

## Why this mutation
I am introducing a dual-decay mechanism to explicitly decouple short-term alpha from long-term trend, addressing the high turnover and signal noise. By combining the VWAP pressure signal with a volume-based liquidity adjustment, I am diversifying the mechanism beyond simple price-based signals to capture liquidity-driven reversals.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Implemented a dual-decay signal structure using a fast-decay (5-bar) alpha component and a slow-decay (120-bar) liquidity-adjusted trend component.** — This addresses the high turnover of the original parent by slowing the overall signal evolution while retaining high-frequency information. Using a longer 120-bar window for the trend component reduces the turnover penalty, which was a identified weakness.
2. **Incorporated an Amihud-style liquidity adjustor defined as (Volume / Value) to weight the VWAP pressure signal.** — Simple VWAP pressure is prone to noise in low-liquidity environments. Weighting by volume-to-value (a proxy for share price/liquidity trade-off) focuses the signal on stocks where the price divergence is most meaningful, enhancing the signal's predictive edge.

