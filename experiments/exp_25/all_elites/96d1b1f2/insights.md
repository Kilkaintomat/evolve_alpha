# Factor `96d1b1f2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a72fdc76`; explore=`32f7d33e`; inspirations=`0b6eb808`, `62ab01e9`

## Why this mutation
The parent factor suffered from extreme turnover and low signal persistence due to its reliance on instantaneous cross-products. By normalizing the liquidity components and applying a 60-bar DECAYLINEAR smoothing mechanism, the signal stability is improved, aligning better with the 126-bar fitness block duration.

## Insights used
- Factor exhibits high signal turnover (275.2) and low rank autocorrelation (0.01). Mutation should introduce decay or smoothing, such as EMA(factor, 5), to reduce churn and stabilize the ranking.
- Target market-neutrality explicitly by residualizing against market returns (m_ret) using REGBETA(ret, mkt_ret, 60) subtraction, as current b2_net_pnl is negative (-0.224).
- Normalize volume by daily turnover or use TS_RANK(v, 60) to ensure the signal is cross-sectionally comparable across liquid stocks.

## Concrete changes from the parent
1. **Implemented cross-sectional normalization for volume and price-pressure components.** — Replacing raw volume with its rank and standardizing price-pressure metrics ensures that the signal remains robust across varying market caps and liquidity regimes.
2. **Introduced market residualization and temporal smoothing.** — Residualizing factor against market returns isolates idiosyncratic alpha, while DECAYLINEAR smoothing (60 bars) significantly reduces turnover from the original excessive levels, improving the net fitness after turnover penalties.

