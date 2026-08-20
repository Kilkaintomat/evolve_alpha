# Factor `651992da` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`aa7e29a9`; explore=`95876600`; inspirations=`fdf7e24c`, `ddc33197`

## Why this mutation
Acting on the insight that the current signal is too fast and noisy, I extended the smoothing windows to improve RankICIR and reduce turnover. I also introduced a path-quality filter based on idiosyncratic volatility which helps address the negative martin_recency observed in recent progeny.

## Insights used
- Turnover is high (162ann) yielding a 0.4 penalty. Increase EMA windows (e.g., 252) or introduce a rank-neutralizing decay to slow the signal and reduce churn.
- Introduce a path-quality check using TS_RANK(TS_STD(res_ret, 60), 252) to down-weight names with extreme idiosyncratic volatility, reducing noise in the top-ranked decile.

## Concrete changes from the parent
1. **Increased EMA window lengths and introduced a path-quality filter.** — Extending the lookback windows for the trend and gap components reduces unnecessary turnover and stabilizes RankIC. The idiosyncratic volatility filter (via TS_STD) penalizes unstable assets, which directly addresses the poor martin_recency observed in high-turnover models.

