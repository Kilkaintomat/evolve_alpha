# Factor `67fa6b8b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b63202a0`; explore=`2332149d`; inspirations=`0550a97c`, `a969e3e9`

## Why this mutation
Increased signal responsiveness by reducing smoothing windows and incorporating an overnight gap component, which directly addresses low RankIC. The strategy balances proven liquidity-conviction mechanisms with novel microstructure features, aiming to improve consistency in varied market regimes.

## Insights used
- turnover_optimization
- new_mechanism
- parameter_tuning

## Concrete changes from the parent
1. **Increased signal responsiveness by halving the EMA smoothing window from 40 to 20.** — High autocorrelation and excessive turnover regularizer penalties indicated that the factor was too slow; reducing the lookback aligns the signal horizon better with the observed 34-bar decay.
2. **Incorporated an overnight gap component: (open/close.shift(1) - 1).** — Previous versions ignored non-trading hour information; adding this microstructure feature captures informational drift, enhancing signal diversity and RankIC edge.
3. **Shifted USDRUB regime lookback window from 60 to 30 days.** — Standard 60-day macro windows were too slow to capture recent FX-driven market shifts; moving to 30 days provides a more adaptive regime-gating mechanism.

