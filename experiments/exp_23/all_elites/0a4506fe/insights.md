# Factor `0a4506fe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b00463ca`; explore=`6ce48835`; inspirations=`9377f032`, `e0bb385b`

## Why this mutation
The current factor suffers from high turnover and noise. I am incorporating an overnight gap signal and replacing linear volatility dampening with a non-linear, robust approach; these changes leverage the identified beneficial insights to stabilize the signal and reduce churn.

## Insights used
- High signal turnover (265.5) significantly penalizes fitness. The current factor uses daily ZSCORE, causing excessive rebalancing. Shift to a slower, decay-smoothed logic to lower turnover below 50.
- The factor lacks overnight-gap information. Incorporate (open / close.shift(1) - 1) as a separate signal component to distinguish between overnight news sentiment and intraday volume-weighted price discovery.
- The volatility dampening (1 / vol_of_vol) is linear, forcing extreme weights on low-vol stocks. Use a non-linear decay or log-transform of the vol_of_vol to prevent single-stock dominance in rank.

## Concrete changes from the parent
1. **Integrated overnight gap (Open/Close_t-1 - 1) as a distinct alpha component to isolate gap-based news signals.** — Separating overnight information from intraday VWAP divergence allows for a more granular Alpha signal, which is known to be a structural source of alpha separate from intraday price discovery.
2. **Replaced linear volatility scaling with a non-linear log-transformed inverse volatility filter.** — Linear inverse volatility dampening disproportionately weights low-volatility names; log-transformation ensures that the signal weights remain robust to extremes in the cross-section, reducing churn.
3. **Extended decay windows to 126 bars and switched to non-linear signal aggregation to lower turnover.** — Aggressive 126-day windows smooth the signal significantly, reducing the reliance on noisy daily ZSCORE and lowering the annual turnover penalty, which directly addresses the high turnover fitness drag.

