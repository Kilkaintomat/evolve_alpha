# Factor `dd48bcef` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8d485223`; explore=`5da4b2fc`; inspirations=`b5e442a2`, `358039ab`

## Why this mutation
I am replacing the sluggish 60-bar EMA with a more responsive 20-bar window and re-calibrating the flow correlation to focus on shorter-term liquidity dynamics. I also introduce an overnight gap component to capture microstructure information that is currently missing, addressing the low rank_ic and excessive signal autocorrelation.

## Insights used
- [strategy_mutation][harmful][high]
- [new_mechanism][beneficial][high]
- [parameter_tuning][harmful][high]

## Concrete changes from the parent
1. **Reduced smoothing window from 60 to 20 bars to increase responsiveness and lower signal decay.** — The previous EMA(60) was too sluggish, causing high rank autocorrelation and poor IC decay. A 20-bar window allows the signal to react faster to price shocks, improving IC and responsiveness to microstructure frictions.
2. **Shortened the flow correlation window from 60 to 20 bars.** — Short-term institutional flow is better captured by faster windows. Long windows were smoothing out the valuable liquidity reversals that this signal aims to exploit.
3. **Incorporated an overnight gap term (open/close) into the flow signal.** — Adding overnight jump information provides a distinct source of alpha compared to pure intraday flow, which helps diversify the signal and improve the rank correlation with forward returns.

