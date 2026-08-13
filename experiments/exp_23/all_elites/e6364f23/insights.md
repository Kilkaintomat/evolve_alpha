# Factor `e6364f23` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`90d0f314`; explore=`0150167a`; inspirations=`cf3d1828`, `8b9d3c7a`

## Why this mutation
This mutation preserves the high-performing volume-price intensity structure while addressing high turnover and market-sensitivity issues. By integrating EMA smoothing, beta-residualization, and a turnover-reducing decay function, we optimize for a more stable and alpha-focused signal.

## Insights used
- Current factor has high turnover (266) causing significant fitness penalty. Add decay or EMA smoothing to the volume-price flow component to lower signal volatility and improve RankICIR.
- The beta-neutral metrics (b2_net_pnl, b2_sharpe) are negative, while raw book performance is positive. This suggests the factor is essentially a directional market beta trade. Incorporate mkt_ret residualization.
- The TS_ARGMAX indicator (10 days) captures too much noise. Replace with a longer 20 or 60-day window to align with structural trend regimes, reducing the signal churn.

## Concrete changes from the parent
1. **Introduced beta-neutralization by regressing the raw signal against market returns.** — The original factor had a strong market beta bias. Removing the beta component allows the signal to capture idiosyncratic alpha, improving the RankIC and consistency of the long-short book.
2. **Replaced the short-term 10-day lookback for TS_ARGMAX with a more stable 60-day window and added DECAYLINEAR smoothing.** — Structural regimes are better captured by longer windows, while DECAYLINEAR smoothing reduces high-frequency signal churn and turnover penalty.

