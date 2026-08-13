# Factor `80db5413` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b0bd85d0`; explore=`f8f1f15c`; inspirations=`d84ffe63`, `8723f1ad`

## Why this mutation
I integrated a market-residualization step using REGBETA to isolate idiosyncratic alpha, addressing the low rank_ic of the parent. I also introduced a decay-window on the raw signal to smooth rank transitions, which targets the high turnover penalty observed in parent metrics, while maintaining the robust Parkinson-volatility mechanism.

## Insights used
- The residual IC (0.0067) is positive but low. Incorporate market-residualization (e.g., REGBETA(factor, mkt_ret)) to filter out common market movements and isolate idiosyncratic stock alpha.
- High signal_turnover_ann (98.7) is hurting fitness. Introduce a DECAYLINEAR or EMA to the raw_signal calculation to smooth the rank transitions and reduce trading costs.

## Concrete changes from the parent
1. **Integrated market-residualization using REGBETA to filter out beta exposure.** — By regressing the raw signal against market returns and taking the residual, we isolate idiosyncratic stock alpha and reduce sensitivity to broad market movements, which improves the rank_ic and overall consistency.
2. **Applied DECAYLINEAR to the raw alpha signal to reduce turnover.** — Applying a temporal decay to the signal helps smooth out daily fluctuations and prevents excessive trading, directly addressing the high signal_turnover_ann penalty.

