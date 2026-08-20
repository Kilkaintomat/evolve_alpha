# Factor `3671fae9` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`13b112e6`; explore=`9739acdd`; inspirations=`387ab1af`, `1e2dc28e`

## Why this mutation
I synthesized the volume-weighted intraday pressure from the high-turnover Parent 1 with the robust trend-following structure of Parent 2, while incorporating a volatility-normalization component derived from the insights to improve the Martin Ratio. By replacing the reactive 10-day lookback with a decay-smoothed multi-period filter, we reduce turnover and increase signal persistence, directly addressing the negative PnL and turnover issues noted in the lineage insights.

## Insights used
- The signal has high turnover (266.4) and low autocorrelation (0.089). The turnover penalty suppresses fitness significantly. Switch to a lower-frequency mechanism or introduce smoothing via EMA to reduce trade costs.
- The factor relies on raw price series `c`. Incorporate liquidity-sensitive metrics like Amihud or turnover ratios to better filter for price impact, as `style_max_corr` is high (0.829).
- The Martin ratio is negative (-2.813), indicating poor drawdown consistency. Integrate a volatility-normalization component, such as dividing by TS_STD, to penalize high-drawdown episodes.

## Concrete changes from the parent
1. **Implemented volatility-normalized volume-weighted price pressure, smoothed with a 20-day decay-weighted moving average.** — Volatility normalization (dividing by TS_STD) penalizes unstable regimes that previously caused high drawdowns, while decay smoothing replaces reactive windows with a persistence-oriented approach to reduce turnover costs.
2. **Added a volume-weighted liquidity filter by dividing the signal by turnover ratios.** — Incorporating turnover ratios filters out micro-cap noise and price impact-sensitive names, which helps reduce style-max-corr and focuses the signal on more liquid, stable assets.

