# Factor `f90fb3e0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ef9dbd23`; explore=`35f2aa02`; inspirations=`159efd09`, `f86a91c1`

## Why this mutation
The parent program suffers from extreme turnover (266) and poor recency performance. By replacing the static wide-window momentum with a shorter 60-day decayed residual return and introducing a cross-sectional volatility-normalized liquidity filter, I increase responsiveness to current regimes while penalizing excessive trading in illiquid names.

## Insights used
- turnover_reduction
- momentum_decay
- liquidity_tuning

## Concrete changes from the parent
1. **Replaced 252-day momentum with a 60-day decayed residual trend.** — Long-term momentum windows are too sluggish for the current market microstructure; shifting to a 60-day decay improves responsiveness to idiosyncratic alpha shifts and reduces the IC decay horizon.
2. **Implemented cross-sectional volatility-normalized liquidity (Amihud) penalty.** — Replacing a static rank penalty with a relative Amihud-based scaler forces the signal to abstain or down-weight names during local micro-liquidity crises, which directly targets the high turnover penalty.

