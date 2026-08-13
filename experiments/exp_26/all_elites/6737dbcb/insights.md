# Factor `6737dbcb` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5b5f76b2`; explore=`2b706ae9`; inspirations=`a1ae36e8`, `9879e883`

## Why this mutation
The current mechanism is highly robust but exhibits poor recency consistency (martin_recency = -4.15). By incorporating an overnight-intraday decomposition and sharpening the trend responsiveness through volatility-adjusted momentum, I am targeting a more balanced alpha stream that better fits the beta-neutral execution requirement.

## Insights used
- turnover_reduction
- strategy_mutation
- recency_tuning

## Concrete changes from the parent
1. **Decomposed returns into overnight (open/close.shift(1)-1) and intraday (close/open-1) components and scaled the gap by its recent relative volume conviction.** — Separating the overnight gap from intraday price action allows the model to isolate behavioral biases (like morning reaction patterns) from daily VWAP pressure, which is currently ignored. This diversification should help improve both recency and style independence.
2. **Replaced the uniform risk_gate with a volatility-adjusted momentum factor (ret / vol_std) and shortened the smoothing window from 60d to 25d.** — A 60d decay is too slow for the recent market regimes observed in the lineage; shortening it to 25d directly addresses the high lag and poor recency performance while maintaining a reasonable turnover profile.

