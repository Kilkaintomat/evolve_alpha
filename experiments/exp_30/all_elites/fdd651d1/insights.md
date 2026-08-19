# Factor `fdd651d1` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`88a25a35`; explore=`64c94fd4`; inspirations=`3d70a220`, `ae5329f3`

## Why this mutation
I have replaced the high-frequency, noisy mean-reversion signal with an idiosyncratic alpha mechanism that integrates volume-price microstructure (VWAP deviation) and overnight gap dynamics, both beta-residualized to align with the fitness target. By applying a longer decay window and ZSCORE normalization, the factor stabilizes positions while mitigating the excessive turnover that plagued the exploration parent.

## Insights used
- strategy_mutation[beneficial][high]: The factor ignores beta-residualization. Explicitly subtract beta * mkt_ret to focus on idiosyncratic stock alpha, improving the RankIC (currently 0.0425).
- strategy_mutation[beneficial][high]: Utilize 'adj_close' to properly account for corporate actions, preventing artificial signals during dividend payouts or splits.
- new_mechanism[beneficial][medium]: Incorporate volume-price interplay by using the ratio of 'value' to 'volume' (VWAP) against 'close' to capture liquidity-based pressure.

## Concrete changes from the parent
1. **Introduced beta-residualization using REGBETA to isolate idiosyncratic stock performance.** — Residualizing returns against the market index ensures the factor focuses on stock-specific alpha, which directly improves the RankIC score and aligns with the primary fitness target.
2. **Integrated an intraday/overnight hybrid signal: VWAP-to-close deviation and overnight return gaps.** — Combining VWAP deviation (a measure of liquidity pressure) and overnight gaps (microstructure mean reversion) captures two distinct, persistent sources of inefficiency that survive the T+1 execution lag better than raw price mean reversion.
3. **Applied DECAYLINEAR(60) and ZSCORE to stabilize the rank distribution and control signal turnover.** — The parent suffered from extreme turnover (1760.3). Longer decay periods and cross-sectional normalization constrain the rank-churn, drastically reducing the turnover penalty which is essential for fitness in the long-only book.

