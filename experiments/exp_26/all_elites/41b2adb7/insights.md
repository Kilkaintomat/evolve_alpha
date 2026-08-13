# Factor `41b2adb7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`76236a91`; explore=`98ea55f3`; inspirations=`0e39c4f6`, `92e952aa`

## Why this mutation
The previous attempt at a beta-neutral factor suffered from excessive turnover and signal decay due to long-term smoothing. I am introducing a multi-horizon mechanism that combines a fast reversal component with a persistent volume-weighted trend, gated by a relative volatility rank to stabilize performance in volatile regimes.

## Insights used
- Factor turnover is too high (146.5). The 252-day EMA smoothing is insufficient at suppressing churn. Reduce sensitivity by using persistent rolling median estimators or longer-term trend decay.
- The beta-neutral book (b2_net_pnl=0.20) outperforms the primary fitness (negative), suggesting the signal captures idiosyncratic alpha well but suffers from suboptimal scaling or noise in the long-only construction.
- Incorporate overnight-intraday gap reversal as a separate mechanism. The current approach adds them linearly; split them to exploit the different information horizons of overnight gaps vs intraday trends.

## Concrete changes from the parent
1. **Replaced single-horizon smoothing with a hybrid signal composed of fast reversal and persistent trend components.** — High turnover metrics suggested the old monolithic signal was too reactive. By separating the alpha into a fast intraday component and a slower trend component, we can optimize the persistence of each independently.
2. **Implemented a relative volatility gate using TS_RANK on 20-day standard deviation over a 252-day lookback.** — Absolute volatility gates are rigid during regime shifts. Relative gates ensure the signal scales consistently regardless of whether the market regime is generally quiet or turbulent.

