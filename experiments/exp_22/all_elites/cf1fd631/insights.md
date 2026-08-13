# Factor `cf1fd631` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`742f8149`; explore=`170fdc57`; inspirations=`6d9182ad`, `a01281c7`

## Why this mutation
I have replaced the high-turnover, noisy components (VWAP pressure and raw relative volume) with a more stable, idiosyncratic macro-tilt and a shorter-term trend mechanism. These changes address the high signal turnover and style correlation identified in the parent, aiming to improve RankICIR and stabilize the book ranking.

## Insights used
- [turnover_optimization][harmful][high]
- [residual_trend][beneficial][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced high-turnover VWAP pressure and relative volume components with an overnight gap and USDRUB macro-trend signal.** — High volume-based turnover was penalizing fitness; moving to price-based gaps and macro-trends adds idiosyncratic signals that are less noisy and more stable, reducing signal turnover.
2. **Shortened the residual trend window from 252 days to 126 days.** — A 252-day window was too slow for the current market environment. Shortening the window captures faster regime shifts and improves the recency-weighted RankICIR.

