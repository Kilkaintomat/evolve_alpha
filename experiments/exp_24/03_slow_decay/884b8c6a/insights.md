# Factor `884b8c6a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cc5d9ff1`; explore=`42539b89`; inspirations=`329ccc1c`, `2b49ef61`

## Why this mutation
I am introducing an overnight gap component as an independent source of microstructure friction and using REGBETA to enforce beta-neutrality, addressing the harmful negative B2 metrics. By dampening extreme liquidity-impact values with SIGNEDPOWER, I improve the stability of the signal while maintaining its responsiveness.

## Insights used
- High factor_autocorr_raw (0.969) indicates slow turnover, but signal_turnover_ann (37.4) is unnecessarily high. Reduce decay window (45) to increase responsiveness and improve recency weighting.
- Introduce a market-residual component using REGBETA to neutralize mkt_ret influence.
- The current signal uses a linear interaction (neutral_signal * raw_liquidity), which may overemphasize outliers. Use SIGNEDPOWER or LOG to dampen extreme liquidity-impact values and improve RICIR.

## Concrete changes from the parent
1. **Integrated overnight gap (close-to-open return) as a distinct microstructure signal component.** — Overnight gaps often capture overnight information processing that intraday signals miss, diversifying the alpha mechanism and reducing reliance on purely intraday VWAP pressure.
2. **Enforced beta-neutrality using REGBETA shift-1 projection.** — Existing beta-neutral book metrics were poor; explicitly removing market beta exposure aligns the ranking with idiosyncratic skill, which is required for high Sortino/Sharpe in the beta-neutral book.
3. **Applied SIGNEDPOWER to liquidity-impact components.** — Liquidity-impact signals are often heavily tailed; damping these with a power transform prevents outliers from dominating the cross-sectional rank, which improves the stability of the RankICIR.

