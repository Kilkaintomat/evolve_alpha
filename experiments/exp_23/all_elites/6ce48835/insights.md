# Factor `6ce48835` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`69a9b5e1`; explore=`0b4d1f2d`; inspirations=`b8eb7054`, `b494b428`

## Why this mutation
Increased lookback windows (to 126/252) to address the high turnover regularizer while maintaining the effective microstructure-trend interaction. Incorporated a tighter liquidity filter to improve signal quality and RankIC stability.

## Insights used
- Factor turnover is high (287.9) leading to a large regularizer (0.72). Current decay windows are too short, causing high signal churn and low RankIC stability. Increase decay windows significantly.
- The momentum component uses a 60-day window which is competing with the short-term microstructure signal. Increase momentum window to 126 or 252 days to improve trend capture and reduce turnover.
- The liquidity filter uses a 60-day quantile(0.2). This is too loose. Tighten to quantile(0.5) to focus on the most liquid stocks and improve the RankIC by reducing noise from illiquid names.

## Concrete changes from the parent
1. **Extended temporal lookback windows for momentum and volatility components.** — Increasing windows from 60 to 126 days reduces signal churn (improving turnover) and helps capture more persistent structural trends rather than noise.
2. **Tightened cross-sectional liquidity filter threshold.** — Raising the quantile threshold from 0.2 to 0.5 ensures that the signal is only computed for the most liquid names, significantly reducing the impact of microstructure noise on the overall RankIC.

