# Factor `23c4b61f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9160d41e`; explore=`2ac23c54`; inspirations=`62137944`, `958ea781`

## Why this mutation
The current alpha lacks a temporal edge and suffers from excessive signal turnover due to a 60-bar EMA reversion. I am introducing an overnight gap reversal feature to exploit microstructure patterns and replacing the short-lookback EMA with a longer DECAYLINEAR(120) to significantly stabilize the ranking and reduce turnover penalties.

## Insights used
- The signal turnover (992.4) is excessively high, causing a 2.48 turnover penalty. The EMA(40) is too short for the combined signal. Increase EMA window to 100+ to reduce turnover.
- Incorporate an overnight gap feature (open/close ratio) to exploit the daily structural liquidity pattern distinct from the 250-bar residual momentum.
- Introduce a PRICE-VOLUME mechanism like volume-weighted price deviation (close/vwap) to capture microstructure inefficiencies instead of pure return reversals.

## Concrete changes from the parent
1. **Replaced short-window EMA smoothing with a longer DECAYLINEAR(120) window.** — Increasing the lookback period and using a linear decay reduces the weight of stale data while providing a smoother, more persistent signal that reduces annual turnover and transaction costs.
2. **Integrated an overnight gap reversal signal defined as the negative ratio of open to the previous day's close.** — Overnight gaps often represent a distinct structural liquidity event; incorporating them as a reversal signal captures mean-reversion behavior not present in intraday residual momentum.
3. **Added a volume-weighted microstructure pressure component (close/vwap).** — Directly capturing the divergence between the last trade and the volume-weighted average price provides a robust microstructure proxy for liquidity pressure that is less noisy than simple returns.

