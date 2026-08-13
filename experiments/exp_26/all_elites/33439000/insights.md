# Factor `33439000` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`28430cd5`; explore=`05801fde`; inspirations=`1d4a2b6c`, `68ecc94e`

## Why this mutation
I am introducing a path-quality penalty based on the ratio of close to the 20-day high to filter out stocks in persistent downtrends, which acts as a liquidity trap. Additionally, I am shortening the decay windows and sharpening the gap-reversal logic to better align with the observed 1.5-bar information decay, thereby reducing turnover costs associated with slow, lagging signals.

## Insights used
- High factor_autocorr_raw (0.984) and low ic_decay_horizon_raw (1.5) indicate the current signal is too slow/laggy to capture intraday alpha, leading to high turnover regularization costs (32.0 signal_turnover_ann).
- Introduce a path-quality factor such as the ratio of current price to the 20-day high to penalize stocks in persistent downtrends, which currently may be shorted as 'liquidity traps'.
- Reduce window lengths (e.g., to 5-10 days) to match the information decay of 1.5 bars.

## Concrete changes from the parent
1. **Introduced a path-quality filter using the ratio of close to the local 20-day maximum price.** — This penalizes stocks in sustained downtrends, which often act as liquidity traps in short-selling strategies. This filter should improve the quality of the short leg of the beta-neutral book by avoiding stocks with negative momentum that are prone to short-squeeze risk.
2. **Reduced window sizes for signal components from 15-20 days to 5-8 days.** — The information decay horizon is approximately 1.5 bars; using 15-day windows was inducing unnecessary lag and increasing turnover. Shortening these windows aligns the factor's 'memory' with the actual data-driven signal duration.

