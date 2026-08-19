# Factor `88a25a35` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`130b06e1`; explore=`0ab675f1`; inspirations=`82579af3`, `769bd7b3`

## Why this mutation
This model introduces an overnight-intraday decomposition combined with liquidity-conditioned momentum, replacing the unstable, high-turnover binary ranking of the parents. By shifting from noisy price-rank correlations to a smoothed, residualized relative-strength mechanism, we aim to improve RankIC stability and lower turnover costs.

## Insights used
- turnover_reduction
- signal_decomposition
- mechanism_replacement
- policy_bias

## Concrete changes from the parent
1. **Decomposed returns into overnight (Close_t-1 to Open_t) and intraday (Open_t to Close_t) components to isolate distinct alpha sources.** — Overnight gaps often reflect information diffusion patterns different from intraday trends; separating them allows for a more targeted alpha extraction that reduces reliance on noisy daily close-to-close returns.
2. **Replaced binary ranking with a continuous Z-scored momentum signal smoothed by a decay window.** — Binary signals discard tail information and cause erratic ranking shifts. Z-scoring preserves the cross-sectional distribution and improves the optimizer's ability to rank names effectively.
3. **Introduced a rolling volatility-based decay for the signal lookback to improve signal persistence.** — Rigid lookback windows fail during regime shifts. Adaptive smoothing using decay-linear weights helps maintain signal quality across varying market volatility.

