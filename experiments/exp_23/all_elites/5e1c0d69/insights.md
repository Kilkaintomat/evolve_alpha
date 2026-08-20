# Factor `5e1c0d69` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e9672d33`; explore=`57ad5356`; inspirations=`775da7c4`, `9c5b4475`

## Why this mutation
This model transitions from the high-churn, short-window quantile momentum of the parent to a regime-conditioned, volume-normalized momentum factor. By incorporating turnover-relative volume and macro-sensitivity to USDRUB, we reduce correlation with style clones and dampen signal volatility to improve the RankICIR.

## Insights used
- Current turnover (178.7) is excessive, severely penalizing fitness. Shift to slower decay mechanisms or use longer-horizon operators like SMA or EMA to smoothen the ranking and reduce churn.
- The negative b2_net_pnl indicates the factor interacts poorly with market-neutrality. Incorporate beta-residualization explicitly using REGBETA(ret, mkt_ret, 252) to ensure the ranking reflects idiosyncratic alpha.
- Style correlation (0.617) suggests it mimics reversal styles. Incorporate macro-conditioning (e.g., USDRUB or Brent trends) to rotate the signal's bias, reducing correlation with standard price-only momentum/reversal clones.

## Concrete changes from the parent
1. **Replaced short-window quantile price position with volume-normalized momentum filtered by a 60-day DECAYLINEAR to lower turnover.** — Short-lookback quantile signals create excessive noise and churn; smoothing the signal over a longer horizon preserves the directional alpha while significantly lowering trading costs.
2. **Integrated macro-conditioning by multiplying the price signal with the 20-day trend of USDRUB.** — This introduces a regime-dependent bias that reduces the signal's correlation with pure momentum strategies and enhances capture of idiosyncratic behavior in the Russian market.
3. **Applied explicit beta-residualization using REGBETA against the IMOEX market return.** — Explicitly removing market beta improves the stability of the long-short book and aligns the factor with idiosyncratic return capture, addressing the poor b2_net_pnl observed in parents.

